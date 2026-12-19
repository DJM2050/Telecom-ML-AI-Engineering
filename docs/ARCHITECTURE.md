# Portfolio Architecture

## Design principles

1. **Data contracts first:** define schemas, units, timestamps, identifiers, missing-value policy, and provenance before modelling.
2. **Reproducibility:** version code and configuration; record data snapshots or synthetic-data seeds; retain evaluation outputs.
3. **Modularity:** separate ingestion, validation, features, training, inference, and presentation.
4. **Operational relevance:** connect model outputs to a decision, owner, confidence level, and recommended next step.
5. **Human control:** network-changing actions remain behind role-based authorization and explicit approval.
6. **Security by design:** least privilege, secret management, input validation, audit logs, and safe defaults.

## Logical flow

Source adapters -> schema validation -> curated datasets -> feature pipelines -> model training/evaluation -> model/API serving -> dashboards and human-approved workflows. Project 15's per-cell forecast candidates and Project 17 human-observation inspection summaries are overlaid on Project 13's site-readiness view as separate domains, not silently blended into Project 11's rule-based risk score. Project 17 evidence remains human-review-required and is not a safety certification.

## Telecom domain coverage

- RAN: cell/site KPIs, availability, accessibility, retainability, mobility, utilization.
- Transport: link utilization, latency, packet loss, availability, capacity.
- Core and services: service-level indicators, session outcomes, service assurance.
- Site infrastructure: power, battery, rectifier, generator, temperature, environmental telemetry.
- Operations: alarms, incidents, work orders, spares, site readiness, and maintenance records.

Metric definitions and vendor-specific counters must be explicitly documented per dataset; names and units are not assumed to be universal.


## Integrated assurance reference pipeline (Project 11)

Project 11 demonstrates a first cross-domain decision layer over a common synthetic site/day data contract:

```text
RAN indicators ─┐
Transport KPIs ─┤
Energy readings ├─> Schema/range checks -> Site aggregation -> Domain risk components
Alarm/ticket data┘                                              |
                                                    Weighted advisory score
                                                               |
                                                   Ranked site review queue
                                                               |
                                                    Engineer review / audit
```

Project 11 can score both its own deterministic synthetic dataset and the canonical site/day output produced by Project 12. Project 12 currently ingests CSV extracts only; it does not yet connect to OSS/BSS, vendor EMS/NMS, ticketing, inventory, or power systems. Those integrations require explicit source adapters, reconciled identifiers, timestamp alignment, vendor-specific metric dictionaries, and authorized data.

The composite score is an explainable screening heuristic with illustrative weights (RAN 40%, transport 25%, operations 25%, energy 10%). Thresholds and weights must be approved by domain owners before any operational pilot. The queue is advisory and has no execution path to the network.


## Source reconciliation layer (Project 12)

Project 12 provides an initial batch-ingestion boundary for independent domain extracts:

```text
RAN CSV ──────────┐
Transport CSV ────┤
Energy CSV ───────┼─> Per-source schema and value validation
Operations CSV ───┘             |
                        Normalize date/site keys
                                 |
                       Outer-join reconciliation
                                 |
                 Coverage flags + missingness report
                                 |
                     Canonical site/day dataset
                                 |
                    Project 11 assurance scoring
```

The current adapter accepts CSV extracts only. It does not yet implement vendor APIs, streaming ingestion, source-specific site-ID crosswalks, timestamp-window alignment, schema registry, or scheduling. Project 12 deliberately preserves missing measurements and reports source coverage; downstream scoring must not interpret absent values as healthy measurements.


## Read-only application service (Project 13)

Project 13 exposes Project 12 reconciliation quality and Project 11 site-priority outputs through FastAPI. It includes environment-configured bearer credentials, coarse role checks, request metadata logging, and a Power BI-compatible CSV export. The API has no write endpoints or network-control capability. Docker packaging uses a non-root user, read-only container filesystem, dropped Linux capabilities, and no-new-privileges. This is a portfolio reference service, not a production carrier security boundary; TLS ingress, managed secrets, rate limiting, enterprise identity, and operational monitoring remain deployment requirements.


## Procurement and site-readiness reconciliation (Project 14)

Project 14 adds an exact-key batch reconciliation layer for purchase orders, warehouse stock, deployed assets, and site bills of materials. It calculates open-order quantities, available warehouse stock, current deployed/on-hand position, delivered-versus-current-position deltas, and BOM-weighted site readiness. Project 13 exposes the resulting item and site datasets through read-only endpoints and Power BI-compatible exports. Model-code aliases, unit conversions, serial-number traceability, goods-receipt confirmation, and vendor ERP/warehouse adapters remain explicit integration requirements.


## AI-RAN forecasting and advisory rApp pattern (Project 15)

Project 15 demonstrates a simulation-first, non-real-time forecasting pattern over a versioned KPM-style cell telemetry contract. It uses chronological feature construction, a Ridge model, a seasonal-naive baseline, and future-window evaluation. The output is an A1-inspired advisory candidate with explicit source-window metadata and mandatory human approval.

The schemas are portfolio contracts, not normative O-RAN specifications. The module has no A1/E2 interface, RIC connection, vendor integration, or network write path. Its purpose is to establish testable telemetry and advisory boundaries before any authorized operator integration is considered.


## Telecom knowledge retrieval and evidence service (Project 08)

Project 08 is a separate read-only retrieval service. Approved knowledge documents are validated, screened for prompt-injection patterns, and indexed for hybrid BM25 + TF-IDF retrieval. The caller's access groups are applied before constructing the scoring corpus. Draft, retired, future-effective, expired, and quarantined documents are excluded. Results expose source version, excerpt offsets, and source-text hash. The FastAPI endpoint uses bearer credentials mapped to document groups and logs metadata without recording raw queries or tokens.

The current release is extractive and retrieval-only: no LLM generation, vector database, or network-control endpoint is present. A future semantic/generative layer must be independently evaluated and threat-modeled before integration.


## Governed operations workflow and simulation (Project 09)

Project 09 turns operational evidence references into a structured change proposal. Its cross-project demonstration consumes a Project 06 synthetic anomaly event, a Project 08 approved runbook citation, a Project 10 deterministic capacity/outage/energy scenario comparison, and Project 13's multi-domain site-readiness record. The digital-twin scenario and full site-readiness record are SHA-256 bound into the proposal evidence digest. It enforces an allowlisted action matrix, risk-tiered independent approvals, a requester/approver separation rule, an approved change window, rollback plan, and idempotency key. High-risk radio parameter proposals require two distinct administrator approvals. Every event is recorded in a SHA-256 hash chain.

The current implementation is simulation-only. Read-only operations return mock data; approved changes produce a simulated result with `real_network_execution=false`. No OSS/NMS/RIC client, network socket, vendor adapter, or production change executor exists. A production integration would require signed approvals, enterprise IAM, persistent idempotency, immutable external audit storage, digital-twin validation, and formal operator change governance.


## Reference architecture and maturity governance

The expanded project-level architecture, O-RAN concept mapping, integration diagram and architecture gates are maintained in [REFERENCE_ARCHITECTURE.md](REFERENCE_ARCHITECTURE.md). The evidence-backed maturity classification for each project is maintained in [PROJECT_MATURITY_MATRIX.md](PROJECT_MATURITY_MATRIX.md). Model evaluation requirements are standardized in [AI_ML_EVALUATION_FRAMEWORK.md](AI_ML_EVALUATION_FRAMEWORK.md), and the executive dashboard KPI contract is documented in [the dashboard specification](../dashboards/TELECOM_OPERATIONS_DASHBOARD_SPEC.md).
