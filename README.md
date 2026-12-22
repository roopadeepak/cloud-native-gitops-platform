# Cloud-Native GitOps & Observability Platform

> Portfolio flagship DevOps / SRE repository for **Deepak Venkatram** — demonstrating production Kubernetes, declarative GitOps (**Argo CD** + **Kustomize**), progressive **Canary Rollouts**, **OpenTelemetry**, **multi-window SLO burn-rate alerting**, and supply-chain security CI/CD.

```mermaid
flowchart LR
    PR["Pull Request"] --> CI["GitHub Actions<br/>ruff · pytest · gitleaks · Trivy"]
    CI -->|build & push| GHCR["GHCR Container Registry"]
    CI -->|merge to main| Git["GitOps Config<br/>k8s/overlays/*"]
    Git --> Argo["Argo CD"]
    Argo --> Staging["Staging<br/>Auto-Sync"]
    Argo --> Prod["Production<br/>Argo Rollouts Canary"]
    Prod --> Prom["Prometheus + Alertmanager<br/>SLO Burn-Rate Rules"]
    Prod --> OTel["OTel Collector"]
    Prod --> Loki["Loki Logs"]
    Prom --> Grafana["Grafana Dashboards"]
    Loki --> Grafana
```

## Highlights

- **Instrumented FastAPI Microservice** (`services/api/`): Structured JSON logging (`x-request-id`), Prometheus RED metrics (`/metrics`), `/healthz` + `/readyz` probes, OpenTelemetry OTLP exporter, pluggable Redis/in-memory store, and configurable fault injection for SLO drills.
- **Hardened Container Image**: Multi-stage `python:3.12-slim`, dedicated non-root user (`UID 10001`), read-only root filesystem, `cap_drop: [ALL]`, and explicit `HEALTHCHECK`.
- **Kubernetes Production Hygiene** (`k8s/`): Namespace enforcing **Restricted** Pod Security Standards, `NetworkPolicy`, `PodDisruptionBudget`, `HorizontalPodAutoscaler`, topology spread constraints, and `ServiceMonitor`.
- **GitOps & Progressive Delivery** (`gitops/` + `k8s/overlays/prod/`): RBAC-scoped Argo CD `AppProject`, `ApplicationSet` for observability Helm charts, auto-synced `staging`, and **Argo Rollouts canary** in `prod` gated by live Prometheus SLO metrics.
- **SRE Observability & Alerting** (`observability/`): OpenTelemetry Collector, Loki, auto-provisioned Grafana **SLO & RED** dashboard, and **multi-window error-budget burn-rate alerts** linked directly to [`docs/RUNBOOK.md`](docs/RUNBOOK.md).
- **CI/CD & Supply-Chain Security** (`.github/workflows/ci.yml`): `ruff`, `pytest`, YAML/K8s validation, `gitleaks` secret scanning, Docker Buildx caching, **Trivy** `CRITICAL/HIGH` CVE gate, Dependabot, and GHCR publishing on `main`.

## Service Level Objectives (SLOs)

| SLI | Target (30d) | Error Budget | Alerting Policy |
| --- | --- | --- | --- |
| Availability (non-5xx ratio) | `99.9%` | `0.1%` | Page on `14.4×` fast burn (5m & 1h); warn on `6×` slow burn (5m & 6h) |
| Latency (`p95`) | `< 300ms` | — | Warning alert after `5m` sustained breach |
| Backing Dependency Readiness | `100%` | — | Page if `service_dependency_ready == 0` for `1m` |

## Quick Start (Local Stack)

```bash
# 1. Run unit tests & lint
make test
make lint

# 2. Validate manifests & compose config
make validate

# 3. Boot API + Redis + OTel Collector + Prometheus + Loki + Grafana
make up
```

Endpoints after `make up`:
- **API & Swagger Docs:** `http://localhost:8080/docs`
- **Prometheus Metrics:** `http://localhost:8080/metrics`
- **Prometheus UI & Alerts:** `http://localhost:9090`
- **Grafana Dashboard:** `http://localhost:3000` (`admin` / `changeme-local` — override via `GRAFANA_ADMIN_PASSWORD`)

## Triggering a Controlled SLO Drill

Set `FAULT_INJECTION_RATE=0.05` on the `api` service in `docker-compose.yml` (5% simulated HTTP 500s) and generate traffic against `http://localhost:8080/api/v1/items`. Watch:
1. Availability dip in Grafana (`Platform API — SLO & RED Metrics`)
2. `HighErrorBudgetBurnFast` transition to `FIRING` in Prometheus
3. Follow [`docs/RUNBOOK.md`](docs/RUNBOOK.md) to diagnose and roll back

## Live Screenshots

Captured from the local Docker Compose stack (`api` + `redis` + `otel-collector` + `prometheus` + `loki` + `grafana`) with real traffic running.

### Grafana — Platform API SLO & RED Metrics
![Grafana SLO and RED Metrics Dashboard](docs/screenshots/grafana_slo_dashboard.jpg)

### Prometheus — Target Health (`3 / 3 UP`)
![Prometheus Target Health](docs/screenshots/prometheus_targets.jpg)

### Prometheus — Multi-Window SLO Burn-Rate Alert Rules
![Prometheus Alerts UI](docs/screenshots/prometheus_alerts.jpg)

### FastAPI — OpenAPI 3.1 Swagger UI
![FastAPI Swagger UI](docs/screenshots/fastapi_swagger_ui.jpg)

### Live `/metrics` Endpoint
![Live Prometheus metrics endpoint](docs/screenshots/prometheus_metrics_raw.jpg)

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Diagrams, trade-offs, and cloud cost notes
- [`docs/RUNBOOK.md`](docs/RUNBOOK.md) — Alert-linked triage and rollback commands
- [`docs/POSTMORTEM-TEMPLATE.md`](docs/POSTMORTEM-TEMPLATE.md) — Blameless incident review template

