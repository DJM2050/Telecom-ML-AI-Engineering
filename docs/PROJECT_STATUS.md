# Project Status Register

| Project | Implementation status | Validation status | Evidence / boundary |
|---|---|---|---|
| 01 RAN Intelligence | Baseline implemented | Passed | Synthetic KPI generator, validation, heuristic risk score, unit tests |
| 02 Fault Prediction | Baseline implemented | Passed | Synthetic alarm classifier and holdout metrics |
| 03 Traffic Forecasting | Baseline implemented | Passed | Seasonal series, lag features, chronological holdout |
| 04 Predictive Maintenance | Baseline implemented | Passed | Synthetic telemetry failure-risk classifier |
| 05 Energy Optimization | Baseline implemented | Passed | Synthetic site-energy regression |
| 06 Network KPI Anomaly Detection | Two-track benchmark implemented | Passed | Canonical synthetic KPI benchmark plus TelecomTS public-data evaluation; 28 tests passed; 32,000 windows, 33 source-scenario groups, 432 temporal/statistical features; supervised HistGradientBoosting F1 0.797 / recall 0.938 on held-out source groups; unsupervised baselines reported; pinned revision and SHA-256 provenance; no site/session or future-time generalization claim |
| 07 QoS & Customer Experience | Baseline implemented | Passed | Synthetic aggregated QoS degradation classifier |
| 08 Telecom RAG Copilot | Hybrid retrieval service and read-only API implemented | Passed | BM25 + TF-IDF; ACL filtering before scoring; prompt-injection quarantine; approval/date filters; source-hash citations; bearer RBAC API; 28-query evaluation with recall/MRR/nDCG/abstention/hard-negative/ACL metrics; 18 tests passed; no LLM |
| 09 Governed Telecom Operations Workflow | Proposal/approval/simulation state machine and cross-project evidence flow implemented | Passed | Deny-by-default action matrix; independent admin approval; two-admin control for radio parameters; change-window and rollback checks; idempotency; evidence-bound approvals; hash-chained audit; Project 06 anomaly + Project 08 citation + Project 10 SHA-256-bound digital-twin scenario + Project 13 authenticated multi-domain site-readiness API traceability; 21 tests passed; human-selected action and independent approval; no live network execution |
| 10 Network Digital Twin | Deterministic scenario simulator integrated with Project 09 | Passed | Four tests passed; baseline vs six-site outage stress comparison, capacity breach/shortfall and energy deltas; SHA-256-bound scenario evidence; not a live twin |
| 11 Integrated Network Assurance | Rule-based integration prototype; canonical CSV input added | Passed | Seven automated tests passed, including canonical CSV handoff |
| 12 Telecom Data Integration | CSV source reconciliation prototype implemented | Passed | Eleven automated tests passed, including sample-feed integration into Project 11 |
| 13 Telecom Operations Intelligence API | Read-only API; inventory endpoints and exports added | Passed | 32 tests passed; site readiness integrates Project 11 assurance, Project 14 inventory, Project 15 AI-RAN forecasts and Project 17 human-inspection evidence with canonical ID validation, severity summaries and SHA-256 digests; authenticated advisory endpoint; strict fail-closed credential parsing; request-ID validation; CSV formula-injection mitigation; Docker smoke passed |
| 14 Telecom Inventory & Site Readiness | PO, warehouse, deployment and BOM reconciliation prototype | Passed | Eleven tests passed for PO/stock/deployment reconciliation, BOM readiness, source validation and exceptions |
| 15 AI-RAN KPI Forecasting & Advisory rApp Pattern | Synthetic KPM-style forecasting and advisory output prototype | Passed | 12 tests passed; composite site/cell time-series isolation; daily cadence enforcement; Pydantic-validated advisory contract; chronological Ridge vs weekly seasonal-naive holdout; no live RIC integration |
| 16 Telecom Site & Equipment Visual Inspection | PyTorch CNN adaptation; synthetic telecom visual-pattern dataset; inference API and UI | Passed | Seven tests passed in CI with CPU PyTorch; deterministic synthetic classes, training/evaluation, model persistence, inference preprocessing and invalid-image rejection. No real telecom imagery or field defect validation. Human review required. |
| 17 Telecom Tower & Antenna Inspection | Optional local YOLO adapter, image-quality gate, typed detections, human-observation checklist, triage, evidence reports and FastAPI | Passed | 33 tests passed in CI; includes Project 13 sample report contract validation; upload/image-size validation, local-only model loading, image-usability checks, typed detection geometry, human-entered observations, triage and evidence serialization. No field imagery or detector accuracy claim; no structural/electrical/RF safety certification. |

## Validation evidence

The latest verified GitHub Actions run [50476075445](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50476075445) passed all 17 project suites, 209 automated tests, and all 18 workflow jobs. Project 13 passed 32 tests, including the authenticated Project 15 AI-RAN advisory endpoint, forecast-to-site readiness overlay and collision controls. Project 09 passed all 21 tests, including authenticated Project 13 site-readiness integration and SHA-256 evidence binding; the end-to-end workflow and generated artifact passed. Project 17 passed 33 tests; Project 16's CPU PyTorch tests passed 7/7. The Project 13 restricted Docker runtime smoke test also passed; Project 09's integrated workflow now includes a SHA-256-bound Project 10 capacity/outage scenario comparison. The Project 13 Docker image built successfully, Compose configuration validated, and the restricted container passed health, authenticated assurance, inventory, AI-RAN advisory and forecast-enriched site-readiness endpoints, and Power BI CSV export checks.

## Status definitions

- **Baseline implemented:** runnable code and local execution instructions exist.
- **Validated:** automated tests and documented evaluation have passed.
- **Deployed:** repeatable deployment and operational checks have been verified.

Synthetic datasets and metrics demonstrate pipeline mechanics only. They do not establish carrier-grade model performance, business savings, or production readiness. Update statuses only with reproducible evidence.

Project 16 is included in the latest verified baseline. Its Dockerfile is included as a deployment path but has not yet had a dedicated container smoke test; the existing container smoke test validates Project 13.

## External portfolio review

The nine public repositories reviewed from Mohammad Jasim Uddin's portfolio, import decisions, MIT attribution, and security/architecture boundaries are recorded in [EXTERNAL_PORTFOLIO_IMPORT_REVIEW.md](EXTERNAL_PORTFOLIO_IMPORT_REVIEW.md).

## External benchmark review

A comparative review of public telecom AI/RAN repositories, portfolio gaps, and prioritized engineering changes is maintained in [EXTERNAL_BENCHMARK_REVIEW.md](EXTERNAL_BENCHMARK_REVIEW.md). Projects 06, 08, and 09 have reproducible benchmark/evidence workflows, including an end-to-end anomaly-to-runbook-to-approved-simulation demonstration. Project 06 now includes a native TelecomTS JSONL adapter and a reproducible public-data benchmark at a pinned revision; the upstream dataset is deliberately excluded from Git and CI source control. Project 08's expanded evaluation remains synthetic and awaits independent telecom SME relevance review.
