# Security and Governance Model — Project 09

## Security invariants

1. Unknown actions are denied by default.
2. No code path connects to a live network, vendor EMS/NMS, or RIC.
3. Read-only operations return mock responses only.
4. Change requests are proposals, not commands.
5. A requester cannot approve their own proposal.
6. High-risk radio parameter changes require two distinct admin approvals.
7. Approvals are bound to the immutable proposal digest and expire after 15 minutes.
8. A simulation must occur inside the approved change window.
9. Parameter keys are allowlisted; arbitrary command execution is unsupported.
10. Audit events are hash-chained and tamper-evident.

## Threat/control matrix

| Threat | Control | Residual limitation |
|---|---|---|
| Unauthorized network change | No live executor; simulation-only | A future adapter must be separately reviewed and isolated |
| Privilege escalation | Role allowlist and independent admin approval | Demo roles are in-memory labels, not enterprise IAM |
| Self-approval | Requester/approver identity separation | Identity proofing is external |
| Replay or duplicate proposal | Idempotency key bound to request digest | Idempotency store is in-memory, not distributed |
| Approval replay | Expiry and proposal digest binding | Production requires signed, externally verifiable approvals |
| Unsafe parameters | Per-action parameter allowlist | Real parameter semantics need vendor/domain validation |
| Change outside window | Start/end enforcement | No external calendar/change freeze integration |
| Audit tampering | SHA-256 hash chain and verification | In-memory log is not immutable external storage |
| Prompt/tool injection | No LLM or arbitrary tool registry | Future agent layer needs independent threat modeling |

## Production requirements not implemented

Enterprise IAM, MFA, signed approvals, persistent transaction store, distributed idempotency, immutable audit retention, ticketing integration, digital-twin pre/post checks, vendor adapter certification, rollback execution, SRE monitoring, and operator change-board approval.


Project 10 contributes deterministic capacity/outage/energy scenario comparisons. Scenario assumptions and outputs are synthetic; their SHA-256 digest is included in the proposal evidence references. A scenario breach is not a prediction, live digital-twin state, or automatic action recommendation. The workflow does not expose a production network executor.
