# Project Status Register

| Project | Implementation status | Validation status | Evidence / boundary |
|---|---|---|---|
| 01 RAN Intelligence | Baseline implemented | Passed | Synthetic KPI generator, validation, heuristic risk score, unit tests |
| 02 Fault Prediction | Baseline implemented | Passed | Synthetic alarm classifier and holdout metrics |
| 03 Traffic Forecasting | Baseline implemented | Passed | Seasonal series, lag features, chronological holdout |
| 04 Predictive Maintenance | Baseline implemented | Passed | Synthetic telemetry failure-risk classifier |
| 05 Energy Optimization | Baseline implemented | Passed | Synthetic site-energy regression |
| 06 Network KPI Anomaly Detection | Two-track benchmark implemented | Passed | Canonical synthetic KPI benchmark plus native TelecomTS JSONL adapter; purged global temporal split, train-only feature imputation, normal-only model fitting; TelecomTS real-data run not yet recorded |
| 07 QoS & Customer Experience | Baseline implemented | Passed | Synthetic aggregated QoS degradation classifier |
| 08 Telecom RAG Copilot | Hybrid retrieval service and read-only API implemented | Passed | BM25 + TF-IDF; ACL filtering before scoring; prompt-injection quarantine; approval/date filters; source-hash citations; bearer RBAC API; 15 tests passed; retrieval artifact published; no LLM |
| 09 Governed Telecom Operations Workflow | Proposal/approval/simulation state machine and cross-project evidence flow implemented | Passed | Deny-by-default action matrix; independent admin approval; two-admin control for radio parameters; change-window and rollback checks; idempotency; evidence-bound approvals; hash-chained audit; Project 06 anomaly + Project 08 citation traceability; 20 tests passed; no live network execution |
| 10 Network Digital Twin | Simulation prototype implemented | Passed | Deterministic capacity/outage/energy scenarios; not a live twin |
| 11 Integrated Network Assurance | Rule-based integration prototype; canonical CSV input added | Passed | Seven automated tests passed, including canonical CSV handoff |
| 12 Telecom Data Integration | CSV source reconciliation prototype implemented | Passed | Eleven automated tests passed, including sample-feed integration into Project 11 |
| 13 Telecom Operations Intelligence API | Read-only API; inventory endpoints and exports added | Passed | Twelve API tests passed, including inventory routes and role-restricted exports; Docker smoke passed |
| 14 Telecom Inventory & Site Readiness | PO, warehouse, deployment and BOM reconciliation prototype | Passed | Eleven tests passed for PO/stock/deployment reconciliation, BOM readiness, source validation and exceptions |
| 15 AI-RAN KPI Forecasting & Advisory rApp Pattern | Synthetic KPM-style forecasting and advisory output prototype | Passed | Chronological Ridge vs seasonal-naive holdout; nine tests passed; no live RIC integration |

## Validation evidence

All 15 project suites passed on Python 3.11. Project 06 includes an independently tested TelecomTS JSONL adapter; public-data benchmark metrics remain pending until a full upstream dataset revision is evaluated locally. The Docker image build, Compose validation, and restricted-container runtime smoke tests are tracked in the [latest validation workflow](VALIDATION_REPORT.md).

## Status definitions

- **Baseline implemented:** runnable code and local execution instructions exist.
- **Validated:** automated tests and documented evaluation have passed.
- **Deployed:** repeatable deployment and operational checks have been verified.

Synthetic datasets and metrics demonstrate pipeline mechanics only. They do not establish carrier-grade model performance, business savings, or production readiness. Update statuses only with reproducible evidence.

## External benchmark review

A comparative review of public telecom AI/RAN repositories, portfolio gaps, and prioritized engineering changes is maintained in [EXTERNAL_BENCHMARK_REVIEW.md](EXTERNAL_BENCHMARK_REVIEW.md). Projects 06, 08, and 09 have reproducible benchmark/evidence workflows, including an end-to-end anomaly-to-runbook-to-approved-simulation demonstration. The public TelecomTS adapter is implemented, with the full dataset run deliberately kept separate from CI to avoid downloading 1.27 GB during every build.
