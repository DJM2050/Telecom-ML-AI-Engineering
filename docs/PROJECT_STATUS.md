# Project Status Register

| Project | Implementation status | Validation status | Evidence / boundary |
|---|---|---|---|
| 01 RAN Intelligence | Baseline implemented | Passed (initial CI run) | Synthetic KPI generator, validation, heuristic risk score, unit tests |
| 02 Fault Prediction | Baseline implemented | Pending portfolio CI | Synthetic alarm classifier and holdout metrics |
| 03 Traffic Forecasting | Baseline implemented | Pending portfolio CI | Seasonal series, lag features, chronological holdout |
| 04 Predictive Maintenance | Baseline implemented | Pending portfolio CI | Synthetic telemetry failure-risk classifier |
| 05 Energy Optimization | Baseline implemented | Pending portfolio CI | Synthetic site-energy regression |
| 06 Anomaly Detection | Baseline implemented | Pending portfolio CI | Synthetic multivariate Isolation Forest |
| 07 QoS & Customer Experience | Baseline implemented | Pending portfolio CI | Synthetic aggregated QoS degradation classifier |
| 08 Telecom RAG Copilot | Retrieval prototype implemented | Pending portfolio CI | TF-IDF retrieval, access-group filtering, citations, abstention; no LLM |
| 09 AI-Assisted Operations | Guardrail prototype implemented | Pending portfolio CI | Mock tools, deny-by-default policy, approval gate, audit events; no network integration |
| 10 Network Digital Twin | Simulation prototype implemented | Pending portfolio CI | Deterministic capacity/outage/energy scenarios; not a live twin |

## Status definitions

- **Baseline implemented:** runnable code and local execution instructions exist.
- **Validated:** automated tests and documented evaluation have passed.
- **Deployed:** repeatable deployment and operational checks have been verified.

Synthetic datasets and metrics demonstrate pipeline mechanics only. They do not establish carrier-grade model performance, business savings, or production readiness. Update statuses only with reproducible evidence.
