# Portfolio Validation Report

## Latest verified result

- Repository: [DJM2050/Telecom-ML-AI-Engineering](https://github.com/DJM2050/Telecom-ML-AI-Engineering)
- Workflow: [Telecom Portfolio Tests — run 100](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50272688720)
- Verified commit: \`85a807dbb7089ed02b78664d888a26d1e6fd60ed\`
- Runtime: Python 3.11
- Project test suites: 15/15 passed
- Automated tests: 153 passed
- Container build and runtime smoke: passed
- Workflow jobs: 16/16 passed

## Test counts by project

| Project | Automated tests |
|---|---:|
| 01 RAN Intelligence | 4 |
| 02 Network Fault Prediction | 4 |
| 03 Traffic Forecasting | 5 |
| 04 Predictive Maintenance | 4 |
| 05 Energy Optimization | 4 |
| 06 Network KPI Anomaly Detection | 25 |
| 07 QoS & Customer Experience | 4 |
| 08 Telecom RAG Copilot | 18 |
| 09 Governed Telecom Operations Workflow | 20 |
| 10 Telecom Network Digital Twin | 4 |
| 11 Integrated Network Assurance | 7 |
| 12 Telecom Data Integration | 11 |
| 13 Telecom Operations Intelligence API | 20 |
| 14 Telecom Inventory & Site Readiness | 11 |
| 15 AI-RAN KPI Forecasting & Advisory | 12 |
| **Total** | **153** |

## Reproducible evidence artifacts

- [Project 06 anomaly benchmark](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50270259942/artifacts/17216046355) — synthetic telemetry, test predictions, and model metrics. This is not a TelecomTS public-data result.
- [Project 08 RAG retrieval evaluation](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50270259942/artifacts/17215202530) — 28 curated queries, per-query relevance ranks, hard-negative outcomes, abstention, and ACL results.
- [Project 09 governance and cross-project evidence](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50270259942/artifacts/17214749375) — read-only simulation, proposal, approval, anomaly evidence, RAG citations, and hash-chained audit.

Artifacts are retained by GitHub Actions for 30 days. Their underlying datasets and runbooks are synthetic sample material, not operator validation.

## Container verification

The verified workflow completed all of the following successfully:

1. Validated the Project 13 Docker Compose configuration.
2. Built the Project 13 Docker image, including Project 14 inventory reconciliation.
3. Started the container as a non-root user with a read-only root filesystem, temporary writable /tmp, all Linux capabilities dropped, and no-new-privileges.
4. Verified the public health endpoint.
5. Verified authenticated network assurance summary access.
6. Verified authenticated inventory site-readiness access.
7. Verified Power BI site-priority and inventory-position CSV exports.
8. Collected container logs and removed the smoke-test container.

The smoke test used synthetic sample feeds and CI-only credentials. No live operator systems or production data were accessed.

## Project 06 TelecomTS adapter

The native TelecomTS adapter is tested using generated fixtures and accepts the upstream JSONL format. It extracts summary statistics from numeric KPI arrays only, validates label agreement, retains identical timestamp windows in the same temporal partition, purges windows crossing split boundaries, and fits only on normal training windows. It reports window-level metrics and explicitly does not claim site/session independence because the documented schema does not expose stable site/session identifiers.

The recommended public-data revision is `1c2e38b09b1719eb31f85fab5a1dc5afdbf0b674` (TelecomTS upstream commit). A real-data run requires a full immutable 40-character Hugging Face commit SHA. The output records that revision, input file byte size, and a streaming SHA-256 fingerprint. The 1.27 GB upstream dataset is not downloaded in CI or committed to this repository. No real TelecomTS performance metrics are claimed until the full dataset has been evaluated. The Project 06 CI artifact above contains synthetic benchmark output only. A dedicated manual GitHub Actions workflow is configured to download the pinned revision, verify the manifest, execute the public-data benchmark, and upload the report; it has not yet been dispatched, so no real-data metrics are claimed. See [run the TelecomTS public benchmark](../.github/workflows/telecomts-public-benchmark.yml).

## Project 08 retrieval evaluation

The expanded 28-query sample evaluation passed in the latest workflow: 25 answerable queries, three no-answer cases, recall@3 1.000, MRR 1.000, nDCG@3 1.000, answerable hit rate 1.000, abstention accuracy 1.000, hard-negative rank-1 rate 0.000, and zero unauthorized results. Precision@3 was 0.347 using a fixed denominator of three. These are deterministic results on a curated synthetic corpus and hand-authored labels, not independent telecom SME or operator validation. The system remains retrieval-only and does not invoke an LLM.

## Project 13 API security validation

The API's 20-test suite verifies public liveness, viewer/analyst/admin permissions, fail-closed handling of missing or malformed credential configuration, duplicate-token rejection, safe request-ID validation, audit-log secret exclusion, and spreadsheet formula-prefix sanitization in CSV output. The Docker smoke test independently confirms the read-only API, authenticated assurance and inventory endpoints, and Power BI exports.

These controls improve the reference implementation but do not replace TLS ingress, a managed identity provider, short-lived credentials, rate limiting, gateway request-size controls, centralized immutable audit, or production security monitoring.

## Project 15 forecasting validation

The 12-test suite verifies input schema/range validation, duplicate rejection, exact daily cadence, prior-observation-only feature engineering, chronological holdout evaluation, site/cell isolation, advisory approval flags, and runtime Pydantic validation of the versioned advisory output contract. The contract rejects executable status, missing approval, out-of-range predictions, and timestamps without timezone information. The baseline is explicitly daily; higher-frequency KPM feeds must be aggregated to daily observations before using its weekly seasonal-naive comparator.

## Current run hygiene

The latest validated implementation uses the current pandas `Series.dt.day_of_week` accessor in Project 15 and includes a regression assertion in the feature-engineering test.

## Scope and limitations

This report proves the tests, benchmark execution, cross-project simulation, and container smoke checks that passed at the referenced workflow commit. Project 06 synthetic metrics are generated from synthetic data. Project 08 retrieval metrics use a small curated sample corpus and query set. Project 09 verifies workflow policy, evidence traceability, approval controls, and simulation mechanics only. Project 15 is a synthetic forecasting and advisory pattern, not a live rApp. None establishes field accuracy, production answer quality, carrier-grade performance, business savings, or deployment into an operator environment. Project 09 has no live network executor. Production adoption requires authorized data, source-specific adapters, enterprise identity, managed secrets, TLS ingress, rate limiting, immutable audit storage, monitoring, operational ownership, and domain-owner approval.
