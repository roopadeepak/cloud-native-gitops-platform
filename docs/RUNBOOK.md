# Incident Runbook — `platform-api`

Quick triage steps linked directly from Prometheus alert annotations (`observability/prometheus/alerts.yml`).

---

## HighErrorBudgetBurnFast
- **Severity:** `critical` (page immediately)
- **Trigger:** 5xx ratio > `14.4 × 0.001` (1.44%) over both `5m` and `1h` windows.
- **Immediate Check:**
  ```bash
  kubectl -n platform-api-prod get pods,rollouts
  kubectl -n platform-api-prod logs -l app.kubernetes.io/name=platform-api --tail=100
  ```
- **Mitigation:**
  1. If a canary rollout is active, abort immediately:
     ```bash
     kubectl argo rollouts abort platform-api-canary -n platform-api-prod
     ```
  2. Check recent image/config commits on `main` and revert via PR (GitOps source of truth).
  3. Verify `service_dependency_ready` in Prometheus for Redis/DB outages.

---

## HighErrorBudgetBurnSlow
- **Severity:** `warning` (investigate during business hours)
- **Trigger:** 5xx ratio > `6 × 0.001` (0.6%) over `6h` and `5m`.
- **Diagnosis:** Break down errors by route & status code in Grafana (*Request Rate by Status Class*), inspect Loki logs filtered by `level="ERROR"`, and correlate `request_id`.
- **Action:** File a tracked bug, pause non-critical releases if error budget drops below 25%, and attach a postmortem draft if user impact exceeded 10 minutes.

---

## HighLatencyP95
- **Severity:** `warning`
- **Trigger:** `service:http_request_duration_seconds:p95_5m > 0.3s` for `5m`.
- **Diagnosis:**
  1. Check HPA replica count & CPU throttling:
     ```bash
     kubectl -n platform-api-prod get hpa
     kubectl -n platform-api-prod top pods
     ```
  2. Inspect p50 vs p99 spread in Grafana — if only p99 spiked, suspect backing cache/Redis timeouts or GC pauses.
- **Mitigation:** Scale replicas temporarily if CPU-bound or rollback slow release.

---

## BackingDependencyDown
- **Severity:** `critical`
- **Trigger:** `service_dependency_ready == 0` for `1m`.
- **Diagnosis:**
  ```bash
  kubectl -n platform-api-prod describe pod -l app.kubernetes.io/name=platform-api
  kubectl -n platform-api-prod exec deploy/platform-api -- python -c "import socket; print(socket.getaddrinfo('redis', 6379))"
  ```
- **Mitigation:** Restore the failing dependency, verify `NetworkPolicy` allows egress on TCP `6379`, and confirm `/readyz` returns `200 OK`.
