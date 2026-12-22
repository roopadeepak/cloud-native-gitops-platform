"""Prometheus RED & SLO metrics definitions."""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests processed",
    ["service", "method", "route", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["service", "method", "route"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)

HTTP_IN_FLIGHT_REQUESTS = Gauge(
    "http_in_flight_requests",
    "Number of HTTP requests currently in flight",
    ["service"],
)

DEPENDENCY_READY = Gauge(
    "service_dependency_ready",
    "Readiness status of backing dependencies (1 = ready, 0 = degraded)",
    ["service", "dependency"],
)

ITEMS_CREATED_TOTAL = Counter(
    "platform_items_created_total",
    "Total domain items created",
    ["service"],
)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
