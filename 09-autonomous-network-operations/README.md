# 09 — Governed Telecom Operations Workflow

**Status: Validated prototype; 21 automated tests and the Project 10 digital-twin evidence integration passed CI run 213.**

A deterministic workflow engine for controlled telecom operations. It combines Project 06 anomaly evidence, Project 08 approved runbook retrieval, Project 10 deterministic digital-twin scenario evidence, Project 13 authenticated site operational readiness, including Project 15 AI-RAN forecasts and Project 17 human-inspection evidence, and Project 09 independent approval/simulation. Site readiness is contextual evidence for the human approver, never an automated authorization gate.

## Workflow

```text
Project 06 anomaly + Project 08 runbook + Project 13 site readiness
                |
       Human-selected operator request
                |
         Policy allowlist
                |
      Change proposal + risk tier
                |
       Independent admin approval
       (two admins for radio params)
                |
       Approved change window
                |
        Mock simulation only
                |
       Hash-chained audit record
```

## Controls

- Deny-by-default action allowlist; unknown tools are rejected.
- Read-only lookups are simulated and audited.
- Network-impacting actions require a structured proposal, rationale, expected impact, rollback plan, change window, idempotency key, and evidence references.
- Requesters cannot approve their own changes.
- Admin approval is required; high-risk radio parameter proposals require two distinct administrators.
- Approval expires after 15 minutes and is bound to the proposal digest.
- Action parameters are allowlisted; arbitrary shell commands and unrecognized parameter keys are rejected.
- Duplicate idempotency keys cannot create duplicate proposals or be reused for different requests.
- Audit events form a SHA-256 hash chain that can be verified for tampering.

## Run

From this directory:

```bash
python operations_guardrails.py --output-dir reports/latest
python -m pytest -q
```

The demo writes `workflow_demo.json` and `audit_chain.json`. The cross-project workflow consumes Project 06 synthetic anomaly output, Project 08 approved runbook retrieval, and Project 13 site readiness through its authenticated viewer API contract. The returned record carries Project 11 network assurance, Project 14 inventory/BOM readiness, Project 15 AI-RAN forecast context, and Project 17 human-observation inspection evidence. It binds anomaly, runbook, digital-twin scenario, and site-readiness evidence into a Project 09 proposal. Both the digital-twin comparison and the full site-readiness record are SHA-256 bound before independent approval. Site readiness is displayed for human review; it does not select the action, approve the change, or automatically block approval. CI publishes a 30-day evidence artifact including anomaly, runbook, site-readiness, digital-twin scenario and approval traceability. [Download the latest governance and integration evidence](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50476598068/artifacts/17304559367).

## State model

`pending_approval -> approved -> simulated`

Alternative terminal states include `rejected` and `expired`. The simulation result explicitly sets `real_network_execution=false`.

## Integration boundaries

The module has no OSS/NMS/RIC adapter, credentials, network socket, or real change executor. Evidence references are identifiers only; no production logs or runbooks are bundled. The project is a policy-engine reference implementation, not a production change-management system.

A production integration would require operator-approved action schemas, enterprise identity, signed approval assertions, ticket/change-system integration, scoped service identities, immutable external audit storage, policy-as-code review, digital-twin validation, observability, and formal operational acceptance.
