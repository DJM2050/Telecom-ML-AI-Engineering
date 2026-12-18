# Security Model — Telecom RAG Copilot

## Trust boundaries

1. Knowledge-base files are untrusted input.
2. Documents are eligible only when approved, in-date, and not flagged by the injection-pattern scanner.
3. Access-group filtering happens before retrieval scoring and before snippets are formed.
4. API authentication maps bearer credentials to one or more document access groups.
5. The response is read-only extractive evidence; it has no network-control tool.

## Controls

| Threat | Control | Residual limitation |
|---|---|---|
| Cross-group disclosure | Pre-retrieval access filtering | Group assignment and token provisioning remain administrator responsibilities |
| Stale procedure | Approval state and effective/expiry dates | Source owner must maintain metadata |
| Prompt injection in documents | Pattern scan and quarantine | Pattern matching cannot identify every adversarial instruction |
| Query injection | No LLM or executable tools | Future generation layer will need separate threat modeling |
| Credential leakage | Bearer tokens excluded from logs | Deployment must use TLS and secret management |
| Sensitive query logging | Log only query length and result metadata | Application/platform access logs may have separate retention |
| Unauthorized network change | No network action endpoints | None within this service; downstream integrations must preserve this boundary |

## Credential format

`TELECOM_RAG_API_KEYS=token-a:engineering,transport;token-b:radio`

Never commit credentials or place them in sample files. Use short-lived credentials and a managed secret store for shared environments.

## Operational checklist

- Review document source, owner, version, approval state, and expiry.
- Assign least-privilege groups.
- Rotate API credentials and use TLS.
- Monitor abstention, retrieval quality, and access-denied events without storing raw sensitive queries.
- Require domain-owner review before any future LLM generation or integration with operator tools.
