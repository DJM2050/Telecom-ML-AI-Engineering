# Workflow Specification — Project 09

## Action classes

| Action | Class | Required authorization |
|---|---|---|
| get_site_status | Read-only | Engineer or admin |
| get_active_alarms | Read-only | Engineer or admin |
| get_capacity_snapshot | Read-only | Engineer or admin |
| draft_incident_ticket | Draft-only | Engineer or admin |
| restart_cell | Change proposal | One independent admin approval |
| change_power_profile | Change proposal | One independent admin approval |
| modify_radio_parameters | High-risk change proposal | Two distinct independent admin approvals |

## Required proposal envelope

Every change proposal includes a target, rationale, expected impact, rollback plan, approved change-window start/end, idempotency key, evidence references, and action-specific allowlisted parameters. Evidence may include Project 06 anomaly IDs, Project 08 runbook citation IDs, Project 10 digital-twin scenario digests, and Project 13 site-readiness IDs. Project 10 outputs are deterministic scenario comparisons, not live network telemetry, and are context for human review only. The Project 13 site-readiness record includes Project 15 advisory-only forecasts and Project 17 human-observation inspection summaries, all bound by the site's SHA-256 evidence digest. Project 13 readiness metrics are contextual inputs for human review only and do not alter policy decisions automatically.

## State transitions

- `pending_approval -> approved`: required approvals recorded before expiry.
- `pending_approval -> rejected`: an authorized administrator rejects the proposal.
- `pending_approval -> expired`: approval TTL elapses.
- `approved -> simulated`: current time is within the approved window and the mock simulation is run.
- `rejected`, `expired`, and `simulated` are terminal states.

No transition invokes a production network adapter.

## Audit

Each event contains a monotonic sequence, UTC timestamp, actor, event type, proposal ID, minimal metadata, previous hash, and SHA-256 event hash. The event digest covers canonical JSON. The verifier checks sequence, chain linkage, and event integrity.
