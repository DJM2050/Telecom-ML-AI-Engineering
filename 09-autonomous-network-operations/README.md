# 09 — Governed Telecom Operations Workflow

**Status: Implemented; policy, approval, simulation, and audit validation pending CI.**

A deterministic workflow engine for controlled telecom operations. It demonstrates how anomaly evidence and approved runbook references can become a bounded change proposal with independent approval, a scheduled change window, a rollback plan, and a tamper-evident audit trail.

## Workflow

```text
Evidence references + operator request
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

The demo writes `workflow_demo.json` and `audit_chain.json`. The cross-project workflow consumes Project 06's synthetic anomaly output and Project 08's approved runbook retrieval, binds their references into a Project 09 proposal, and simulates the approval path. CI publishes a 30-day evidence artifact including the integrated anomaly-to-runbook-to-approval simulation. [Download the latest governance and integration evidence](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50254443932/artifacts/17208506168).

## State model

`pending_approval -> approved -> simulated`

Alternative terminal states include `rejected` and `expired`. The simulation result explicitly sets `real_network_execution=false`.

## Integration boundaries

The module has no OSS/NMS/RIC adapter, credentials, network socket, or real change executor. Evidence references are identifiers only; no production logs or runbooks are bundled. The project is a policy-engine reference implementation, not a production change-management system.

A production integration would require operator-approved action schemas, enterprise identity, signed approval assertions, ticket/change-system integration, scoped service identities, immutable external audit storage, policy-as-code review, digital-twin validation, observability, and formal operational acceptance.
