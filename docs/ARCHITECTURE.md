# Architecture & Design Trade-offs

## System Overview

```mermaid
flowchart LR
    Dev["Developer PR"] --> CI["GitHub Actions<br/>ruff · pytest · gitleaks · Trivy"]
    CI -->|push image| GHCR["GHCR<br/>platform-api:sha"]
    CI -->|merge to main| GitOps["Git Repo<br/>k8s/overlays/*"]

    GitOps --> ArgoCD["Argo CD<br/>AppProject + ApplicationSet"]
    ArgoCD -->|auto-sync| Staging["Kubernetes: staging<br/>Deployment (2 replicas)"]
    ArgoCD -->|PR-gated sync| Prod["Kubernetes: prod<br/>Argo Rollouts Canary"]

    Prod -->|metrics /metrics| Prom["Prometheus + Alertmanager<br/>SLO Burn-Rate Alerts"]
    Prod -->|OTLP :4318| OTel["OpenTelemetry Collector"]
    Prod -->|JSON stdout| Loki["Loki Logs"]
    Prom --> Grafana["Grafana<br/>SLO & RED Dashboard"]
    Loki --> Grafana
    Prom -.->|AnalysisTemplate gate| Prod
```

## Key Design Decisions

| Decision | Choice | Why / Trade-off |
| --- | --- | --- |
| **Deployment Engine** | Kustomize + Argo CD | Zero template sprawl across `staging`/`prod` overlays; Helm reserved for third-party charts (`kube-prometheus-stack`, `loki`, `otel-collector`). |
| **Prod Rollouts** | Argo Rollouts Canary (10% → 25% → 50% → 100%) | Limits blast radius and auto-aborts when Prometheus reports error rate > 0.5% or p95 latency > 300ms. |
| **Alerting Strategy** | Multi-window SLO burn-rate (14.4x fast / 6x slow) | Eliminates noisy static threshold alerts while catching genuine user-facing outages quickly. |
| **Container Hardening** | Multi-stage `python:3.12-slim`, UID `10001`, `readOnlyRootFilesystem`, `drop: [ALL]` | Shrinks attack surface and satisfies Kubernetes **Restricted** Pod Security Standards. |
| **Observability** | OpenTelemetry + Prometheus + Loki + Grafana | Vendor-neutral instrumentation with single-line JSON logs correlated by `x-request-id`. |
| **Storage Layer** | Pluggable `ItemStore` (Redis / In-memory) | Keeps unit tests sub-second with zero mocking hacks while supporting real backing dependencies locally. |

## Cost Notes (Cloud Deployment)
- **Local / Lab (`kind` or `k3s`):** \$0 (runs cleanly on Docker Compose or a single 4 vCPU / 8 GB VM).
- **Managed Cloud (EKS / GKE):** Use spot/preemptible worker nodes for `staging`, cap Prometheus retention at `15d` locally, and disable verbose OTel debug exporters in production.
