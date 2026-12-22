from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.store import InMemoryStore


def _make_client(fault_rate: float = 0.0) -> TestClient:
    settings = Settings(
        app_name="platform-api-test",
        app_version="1.2.3",
        environment="test",
        slo_error_injection_rate=fault_rate,
    )
    return TestClient(create_app(settings=settings, store=InMemoryStore()))


def test_root_and_probes() -> None:
    client = _make_client()

    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["version"] == "1.2.3"
    assert "x-request-id" in root.headers

    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json()["status"] == "ready"


def test_item_lifecycle_and_not_found() -> None:
    client = _make_client()

    created = client.post("/api/v1/items", json={"title": "Canary Rollout Check", "owner": "deepak"})
    assert created.status_code == 201
    item = created.json()
    assert item["title"] == "Canary Rollout Check"

    listing = client.get("/api/v1/items")
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    fetched = client.get(f"/api/v1/items/{item['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["owner"] == "deepak"

    missing = client.get("/api/v1/items/does-not-exist")
    assert missing.status_code == 404


def test_metrics_endpoint_exposes_red_series() -> None:
    client = _make_client()
    client.get("/healthz")
    client.post("/api/v1/items", json={"title": "SLO Signal", "owner": "sre"})

    res = client.get("/metrics")
    assert res.status_code == 200
    body = res.text
    assert "http_requests_total" in body
    assert "http_request_duration_seconds_bucket" in body
    assert "platform_items_created_total" in body


def test_readiness_returns_503_when_store_unhealthy() -> None:
    class FailingStore(InMemoryStore):
        def ping(self) -> bool:
            return False

    app = create_app(
        settings=Settings(app_name="platform-api-test", environment="test"),
        store=FailingStore(),
    )
    client = TestClient(app)
    assert client.get("/readyz").status_code == 503


def test_fault_injection_triggers_500_for_slo_drills() -> None:
    client = _make_client(fault_rate=1.0)
    assert client.get("/api/v1/items").status_code == 500
