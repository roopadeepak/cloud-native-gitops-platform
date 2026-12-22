# Incident Postmortem — [YYYY-MM-DD] [Short Title]

- **Severity:** SEV-1 / SEV-2 / SEV-3
- **Duration:** `[start UTC]` – `[end UTC]` (`XX min`)
- **SLO Impact:** `X.XX%` of 30-day error budget consumed
- **Owner:** Deepak Venkatram

## Summary
One concise paragraph covering what happened, user impact, and how service was restored.

## Timeline (UTC)
- `HH:MM` — Alert fired (`HighErrorBudgetBurnFast`)
- `HH:MM` — Mitigation started (e.g., canary aborted / rollback PR opened)
- `HH:MM` — Metrics returned inside SLO threshold

## Root Cause & Contributing Factors
- Primary technical trigger
- What allowed it past pre-prod checks

## What Went Well / What Didn't
- **Went well:** Alerts fired accurately, rollback was fast
- **Needs improvement:** Missing synthetic check or canary weight pause too short

## Action Items
| Action | Owner | Priority | Due |
| --- | --- | --- | --- |
| Add regression test covering failure mode | @owner | P1 | YYYY-MM-DD |
