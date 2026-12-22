"""FastAPI service instrumented with Prometheus RED metrics, structured JSON logs, and OTel tracing."""

from __future__ import annotations

import logging
import random
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .config import Settings, load_settings
from .metrics import (
    DEPENDENCY_READY,
    HTTP_IN_FLIGHT_REQUESTS,
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_TOTAL,
    ITEMS_CREATED_TOTAL,
    render_metrics,
)
from .store import ItemStore, build_store
from .telemetry import configure_logging, configure_otel, request_id_ctx

logger = logging.getLogger("platform_api")


class ItemCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    owner: str = Field(min_length=2, max_length=80)


def create_app(settings: Settings | None = None, store: ItemStore | None = None) -> FastAPI:
    cfg = settings or load_settings()
    configure_logging(cfg)

    app = FastAPI(
        title="Cloud-Native GitOps Platform API",
        version=cfg.app_version,
        docs_url="/docs",
        redoc_url=None,
    )

    if store is None:
        active_store, backend_name = build_store(cfg.redis_url)
    else:
        active_store, backend_name = store, "custom"

    app.state.settings = cfg
    app.state.store = active_store
    app.state.backend_name = backend_name
    app.state.otel_enabled = configure_otel(app, cfg)

    DEPENDENCY_READY.labels(service=cfg.app_name, dependency=backend_name).set(1)

    @app.middleware("http")
    async def observability_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        req_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        token = request_id_ctx.set(req_id)
        start = time.perf_counter()
        HTTP_IN_FLIGHT_REQUESTS.labels(service=cfg.app_name).inc()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["x-request-id"] = req_id
            return response
        finally:
            duration = time.perf_counter() - start
            route_obj = request.scope.get("route")
            route = getattr(route_obj, "path", request.url.path)
            HTTP_IN_FLIGHT_REQUESTS.labels(service=cfg.app_name).dec()
            HTTP_REQUESTS_TOTAL.labels(
                service=cfg.app_name,
                method=request.method,
                route=route,
                status_code=str(status_code),
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                service=cfg.app_name,
                method=request.method,
                route=route,
            ).observe(duration)
            if route != "/metrics":
                logger.info(
                    "http_request_completed",
                    extra={
                        "fields": {
                            "method": request.method,
                            "route": route,
                            "status_code": status_code,
                            "duration_ms": round(duration * 1000, 2),
                        }
                    },
                )
            request_id_ctx.reset(token)

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {
            "service": cfg.app_name,
            "version": cfg.app_version,
            "environment": cfg.environment,
            "backend": app.state.backend_name,
        }

    @app.get("/healthz", tags=["probes"])
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["probes"])
    def readiness() -> dict[str, object]:
        ok = app.state.store.ping()
        DEPENDENCY_READY.labels(service=cfg.app_name, dependency=app.state.backend_name).set(1 if ok else 0)
        if not ok:
            raise HTTPException(status_code=503, detail="backing store unavailable")
        return {"status": "ready", "backend": app.state.backend_name}

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        body, content_type = render_metrics()
        return Response(content=body, media_type=content_type)

    @app.get("/api/v1/items", tags=["items"])
    def list_items() -> dict[str, object]:
        if cfg.slo_error_injection_rate > 0 and random.random() < cfg.slo_error_injection_rate:
            raise HTTPException(status_code=500, detail="simulated fault injection")
        items = [item.to_dict() for item in app.state.store.list_items()]
        return {"count": len(items), "items": items}

    @app.post("/api/v1/items", status_code=201, tags=["items"])
    def create_item(payload: ItemCreate) -> dict[str, str]:
        item = app.state.store.create_item(title=payload.title, owner=payload.owner)
        ITEMS_CREATED_TOTAL.labels(service=cfg.app_name).inc()
        logger.info("item_created", extra={"fields": {"item_id": item.id, "owner": item.owner}})
        return item.to_dict()

    @app.get("/api/v1/items/{item_id}", tags=["items"])
    def get_item(item_id: str) -> dict[str, str]:
        item = app.state.store.get_item(item_id)
        if not item:
            raise HTTPException(status_code=404, detail="item not found")
        return item.to_dict()

    return app


app = create_app()
