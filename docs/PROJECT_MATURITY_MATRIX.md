# Project Maturity and Evidence Matrix

**Snapshot:** 19 December 2026  
**Source of truth:** [Project status register](PROJECT_STATUS.md) and [validation report](VALIDATION_REPORT.md).

This matrix distinguishes software verification from integration, field validation and production deployment. A green CI run is not a production-readiness claim.

## Maturity scale

| Level | Meaning | Minimum evidence |
|---|---|---|
| M0 — Planned | Design or roadmap only | Scope, owner and acceptance criteria |
| M1 — Runnable prototype | Reproducible local execution | Run instructions, sample/synthetic input and output |
| M2 — Test-validated prototype | Automated tests and documented evaluation pass | CI evidence, tests, limitations and reproducible commands |
| M3 — Portfolio-integrated prototype | Consumed by another project through a defined contract | Integration tests, versioned schemas and failure handling |
| M4 — Field-validated | Evaluated with authorized representative operational data | SME-labelled data, site/time-aware evaluation and documented field acceptance |
| M5 — Production-operated | Approved, deployed and monitored in an operator environment | Security, resilience, support, change governance, SLOs and operational ownership |

## Current project evidence

| Project | Current evidence-backed maturity | Integration / validation notes |
|---|---|---|
| 01 RAN Intelligence | M2 | Synthetic KPI generation, validation and heuristic risk scoring |
| 02 Network Fault Prediction | M2 | Synthetic alarm classification and holdout metrics |
| 03 Traffic Forecasting | M2 | Seasonal baseline and chronological holdout |
| 04 Predictive Maintenance | M2 | Synthetic telemetry failure-risk classifier |
| 05 Energy Optimization | M2 | Synthetic site-energy regression baseline |
| 06 Network KPI Anomaly Detection | M3 | Public TelecomTS source-group benchmark plus synthetic track; 32,000 windows; 432 features; supervised HistGradientBoosting F1 0.797 / recall 0.938 in documented source-group holdout; no site/session or future-time generalization claim |
| 07 QoS & Customer Experience | M2 | Synthetic aggregated QoS degradation classifier |
| 08 Telecom RAG Copilot | M3 | Hybrid retrieval, access filtering, injection quarantine, source-hash citations and read-only API; no LLM generation |
| 09 Governed Operations Workflow | M3 | Evidence-bound cross-project workflow, independent approvals, audit chain and simulated outcome |
| 10 Network Digital Twin | M3 | Deterministic scenarios integrated as evidence in Project 09; not a live twin |
| 11 Integrated Network Assurance | M3 | Project 12 canonical CSV handoff and Project 13 service integration |
| 12 Telecom Data Integration | M3 | CSV source reconciliation and Project 11 handoff |
| 13 Telecom Operations Intelligence API | M3 | Read-only integration of assurance, inventory, AI-RAN advisory and human-inspection evidence; Docker smoke test |
| 14 Telecom Inventory & Site Readiness | M3 | Reconciliation surfaced through Project 13 API and Power BI exports |
| 15 AI-RAN KPI Forecasting & Advisory | M3 | Project 13 forecast overlay; Ridge vs seasonal-naive future holdout; advisory-only |
| 16 Telecom Site & Equipment Visual Inspection | M2 | PyTorch CNN on synthetic visual patterns; no real equipment imagery |
| 17 Telecom Tower & Antenna Inspection | M3 | Project 13 report-schema and site-summary integration; optional local YOLO adapter; no field-validated detector |

**No project is currently claimed at M4 or M5.** Integrated demonstrations use synthetic feeds; Project 06 also includes a public dataset benchmark. M3 means repository-level software integration, not operator-system integration.

## Portfolio-wide CI baseline

Latest recorded validation: [CI run 213](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50476598068).

- 17/17 project suites passed.
- 209 automated tests passed.
- 18/18 workflow jobs passed.
- Project 13 container build and restricted runtime smoke test passed.
- Project 09 evidence workflow passed.

See [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for per-project test counts and caveats.

## Evidence required to advance maturity

| Transition | Required work |
|---|---|
| M1 → M2 | Deterministic tests, lint/type checks where appropriate, documented run path, CI and negative-path tests |
| M2 → M3 | Versioned contracts, integration tests, identity/failure handling, traceability and data-quality reporting |
| M3 → M4 | Authorized representative operational data, independent labels, domain SME review, site/time-separated evaluation and field acceptance |
| M4 → M5 | Production threat model, enterprise IAM, deployment hardening, SLOs, observability, DR, support model, change control and operator approval |

## Portfolio release acceptance

- CI evidence linked and commit SHA recorded.
- Metrics regenerated from a reproducible run or clearly marked historical.
- Synthetic, public and authorized operational datasets distinguished.
- Model cards and data cards describe intended use, limitations and failure modes.
- APIs and schemas remain backward-compatible or include a migration note.
- No secrets, private topology, subscriber identifiers or confidential operator information committed.
