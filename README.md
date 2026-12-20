# Telecom ML & AI Engineering


> **BARI Technologies** · *Technology That Moves Business Forward.*  
> This is BARI Technologies' dedicated telecommunications engineering showcase. Telecom remains a separate sector portfolio; cybersecurity, digital health and other domains retain their own repositories and technical evidence. See the [BARI Technologies corporate portfolio](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0).

**Telecom network intelligence • Applied machine learning • AI-enabled operations • MLOps**

An evidence-led engineering portfolio applying machine learning, GenAI, data engineering, and operational analytics to RAN, transport, core/service assurance, site infrastructure, energy, QoS, and network operations.

> **Implementation integrity:** Every project is a runnable prototype or documented roadmap. Synthetic evaluation is not evidence of field performance. No carrier data, confidential configuration, or customer-identifiable information is included.

> **Domain boundary:** This repository is dedicated to **Telecommunications**. Cybersecurity, digital health and other sectors are maintained as separate domain portfolios. Telecom-specific security controls may be documented here as architecture requirements, but standalone cybersecurity projects do not belong in this telecom project sequence.


## Domain reference architecture

<p align="center"><img src="assets/telecom-domain-reference-architecture.svg" alt="Telecom reference architecture connecting OSS/BSS, RAN, transport, core, sites and inventory through data quality and feature engineering to AI analytics, read-only insights and human-governed operations" width="100%"/></p>

The diagram separates source systems, data engineering, intelligence services and controlled operational consumption. It is a reference design: it does not imply carrier production integration, live-network validation or authorization for autonomous network changes.

## Project portfolio

| # | Project | Current deliverable | Status |
|---|---|---|---|
| 01 | [RAN Intelligence](01-ran-intelligence/) | KPI generator, validation, cell risk scoring, unit tests | Validated |
| 02 | [Network Fault Prediction](02-network-fault-prediction/) | Synthetic alarm classifier, holdout metrics, tests | Validated |
| 03 | [Traffic Forecasting](03-traffic-forecasting/) | Seasonal series, lag features, chronological Ridge baseline | Validated |
| 04 | [Predictive Maintenance](04-predictive-maintenance/) | Synthetic telemetry and failure-risk classifier | Validated |
| 05 | [Energy Optimization](05-energy-optimization/) | Site energy regression baseline | Validated |
| 06 | [Network KPI Anomaly Detection](06-network-anomaly-detection/) | Canonical KPI benchmark plus 32,000-window TelecomTS public-data evaluation; supervised and unsupervised baselines, pinned revision and SHA-256 provenance | Validated benchmark prototype |
| 07 | [QoS & Customer Experience](07-qos-customer-experience/) | Aggregated QoS degradation classifier | Validated |
| 08 | [Telecom RAG Copilot](08-telecom-rag-copilot/) | BM25 + TF-IDF, pre-score ACLs, injection quarantine, cited evidence, RBAC API, 28-query ranking/abstention evaluation | Validated prototype |
| 09 | [Governed Telecom Operations Workflow](09-autonomous-network-operations/) | Independent approvals, risk-tiered policy, evidence-bound proposals, change windows, hash-chained audit, integrated anomaly/runbook/digital-twin/site-readiness evidence | Validated prototype |
| 10 | [Telecom Network Digital Twin](10-telecom-digital-twin/) | Deterministic capacity/outage/energy scenarios, SHA-256-bound into Project 09 governance evidence | Validated prototype |
| 11 | [Integrated Network Assurance](11-integrated-network-assurance/) | Multi-domain site risk aggregation and explainable priority queue; canonical Project 12 CSV handoff | Validated prototype |
| 12 | [Telecom Data Integration](12-telecom-data-integration/) | RAN, transport, energy and operations CSV reconciliation with data-quality reporting | Validated prototype |
| 13 | [Telecom Operations Intelligence API](13-telecom-platform/) | Read-only FastAPI integrating Project 11 assurance, Project 14 inventory readiness, Project 15 advisory-only AI-RAN forecasts and Project 17 human-inspection evidence; strict RBAC, Power BI exports and restricted Docker packaging | Validated prototype |
| 14 | [Telecom Inventory & Site Readiness](14-telecom-inventory-analytics/) | PO, warehouse, deployed-asset and site-BOM reconciliation | Validated prototype |
| 15 | [AI-RAN KPI Forecasting & Advisory rApp Pattern](15-ai-ran-kpi-forecasting-rapp/) | Site/cell-isolated daily KPM forecasting, weekly baseline, Pydantic-validated advisory-only policy candidates | Validated prototype |
| 16 | [Telecom Site & Equipment Visual Inspection](16-telecom-visual-inspection/) | PyTorch CNN, synthetic visual patterns, training/evaluation, inference, FastAPI and Streamlit | Validated prototype |
| 17 | [Telecom Tower & Antenna Inspection](17-tower-antenna-inspection/) | Optional local YOLO detector, image-usability gate, human-observation checklist, conservative triage, JSON/CSV evidence and FastAPI | Validated software prototype; no field detector validation |

**Latest verified baseline:** 17 project suites, 209 automated tests, and 18 successful workflow jobs, including the restricted Project 13 Docker runtime smoke test. Verified on 19 December 2026 in [CI run 213](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50476598068), including the four-project Project 09 evidence workflow. Project 17 passed 32 tests in [CI run 162](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50391155284). This validates the software prototype only; no field detector accuracy or safety certification is claimed. See the [validation report](docs/VALIDATION_REPORT.md).

**Status key:** Validated means automated tests passed for the documented prototype. It does not mean production-ready, carrier-grade, deployed, or validated against live network outcomes.

## Target architecture

<p align="center">
  <img src="assets/telecom-solution-architecture.svg" alt="Telecom solution architecture from network and site data sources through data engineering, AI and ML services, read-only insights, and human governance" width="100%"/>
</p>

```mermaid
flowchart TB
  A[OSS/BSS • RAN • Transport • Core • Sites • Inventory • Tickets] --> B[Ingestion and data quality]
  B --> C[Curated data and feature layer]
  C --> D[ML • Forecasting • Anomaly detection • RAG • Vision]
  D --> E[Read-only APIs • Dashboards • Alerts]
  E --> F[Human review • Policy • Audit]
```

This is a target architecture, not a claim that all components are deployed. See the detailed [solution architecture and end-to-end workflows](docs/END_TO_END_WORKFLOWS.md).

## Architecture, maturity & engineering evidence

The 17 projects are organized as an integrated, read-only telecom intelligence reference architecture spanning source reconciliation, network analytics, AI-RAN forecasting, inventory readiness, visual inspection, evidence retrieval and governed operational simulation.

- [End-to-end solution architecture and workflow diagrams](docs/END_TO_END_WORKFLOWS.md) — data ingestion, inventory reconciliation, AI/ML lifecycle and governed operations.
- [Reference architecture and O-RAN alignment](docs/REFERENCE_ARCHITECTURE.md) — project integration diagram, domain responsibilities, interface boundaries and architecture gates.
- [Project maturity matrix](docs/PROJECT_MATURITY_MATRIX.md) — evidence-backed M0–M5 definitions and current maturity for all 17 projects. No field-validated or production-operated status is claimed.
- [AI/ML evaluation framework](docs/AI_ML_EVALUATION_FRAMEWORK.md) — temporal/site-aware evaluation, baselines, model metrics, failure analysis and reproducibility requirements.
- [Runnable Streamlit operations dashboard](dashboards/README.md) — executive overview, network assurance, AI-RAN advisory, inventory, field inspection, data quality and role-protected CSV exports. [Dashboard specification and KPI dictionary](dashboards/TELECOM_OPERATIONS_DASHBOARD_SPEC.md).

## Implemented technology

Python, pandas, NumPy, scikit-learn, FastAPI, Pydantic, pytest, GitHub Actions, Docker, Power BI export integration, an optional PyTorch vision module (Project 16), and an optional local YOLO inspection adapter (Project 17).

## Technology roadmap

PostgreSQL, DuckDB, XGBoost/LightGBM, TensorFlow, Spark, Kafka, MLflow, Qdrant, Grafana, and Kubernetes are candidate technologies for future extensions; their appearance here is not a claim that they are currently implemented across the portfolio.

## Engineering and data safeguards

- Use synthetic, public, or explicitly authorized data only.
- Document provenance, license, schema, units, time windows, missingness, and limitations.
- Never commit subscriber identifiers, customer locations, credentials, private keys, production IPs, or confidential topology.
- Use temporal/site-aware validation where relevant; avoid leakage.
- Report operationally meaningful metrics: precision/recall, false-alert burden, forecast error, calibration, drift, and lead time.
- Keep network-changing actions behind role-based authorization, policy checks, audit logs, and explicit human approval.

## Run locally

\`\`\`bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
\`\`\`

Each project README contains its run and test commands. The GitHub Actions workflow runs all project suites independently on Python 3.11, followed by a container build and runtime smoke test.

## Repository structure

\`\`\`text
01-ran-intelligence/             06-network-anomaly-detection/
02-network-fault-prediction/     07-qos-customer-experience/
03-traffic-forecasting/          08-telecom-rag-copilot/
04-predictive-maintenance/       09-autonomous-network-operations/
05-energy-optimization/          10-telecom-digital-twin/
11-integrated-network-assurance/  12-telecom-data-integration/  13-telecom-platform/
14-telecom-inventory-analytics/  16-telecom-visual-inspection/
17-tower-antenna-inspection/
datasets/ notebooks/ src/ models/ pipelines/
dashboards/ tests/ deployment/ docs/ .github/workflows/
\`\`\`

See the [external benchmark review](docs/EXTERNAL_BENCHMARK_REVIEW.md) and [external portfolio import review](docs/EXTERNAL_PORTFOLIO_IMPORT_REVIEW.md) for a comparative gap analysis and prioritized roadmap. See [Project 13 API and deployment guide](13-telecom-platform/README.md), [Project 14 inventory reconciliation](14-telecom-inventory-analytics/README.md), [CONTRIBUTING.md](CONTRIBUTING.md), [architecture](docs/ARCHITECTURE.md), and [project status register](docs/PROJECT_STATUS.md).

Maintained by **Dereje Jara** — technology strategy and governance, telecom systems, enterprise architecture, and applied AI/ML.

[GitHub profile](https://github.com/DJM2050) · [Repository](https://github.com/DJM2050/Telecom-ML-AI-Engineering)
