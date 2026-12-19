# Telecom Operations Intelligence Dashboard Specification

**Purpose:** define an executive and engineering dashboard over the portfolio's existing Project 13 read-only API and Power BI-compatible CSV exports.

**Implementation status:** specification and KPI dictionary are implemented; a runnable Streamlit dashboard is available at [dashboards/app.py](app.py) with setup instructions in [dashboards/README.md](README.md). This is a local dashboard client for the existing read-only API, not a deployed Power BI workspace or live operator dashboard.

## 1. Audience and decision use

| View | Audience | Decisions supported |
|---|---|---|
| Executive overview | CTO / Technology leadership | Highest operational risks, readiness gaps and resource constraints |
| Network assurance | RAN / TX / Core / Operations | Sites needing engineering review and evidence behind priority |
| RAN performance | RAN planning and optimization | Cells showing utilization pressure or forecast advisory signals |
| Energy and site resilience | Energy / Facilities / Regional operations | Sites needing power/energy investigation |
| Inventory and deployment | Supply chain / Regional technical operations | BOM shortages, available stock and PO-to-deployment gaps |
| Field inspection | Field operations / OHS / structural SMEs | Inspection observations requiring competent-person review |
| Data quality and model assurance | Data / AI engineering | Whether feeds are complete, fresh, traceable and fit for analysis |

## 2. Recommended pages

### A — Executive operational overview
- Site count by advisory priority band.
- Critical/high review queue and trend by reporting period.
- Domain risk components: RAN, transport, operations and energy.
- Inventory/site-readiness exceptions.
- Forecast coverage and count of threshold-exceeding advisory candidates.
- Inspection observations requiring human review.
- Source freshness, data coverage and last successful refresh.

### B — Network assurance
- Ranked site review queue with explainable component scores.
- Site and region filters.
- Availability, accessibility, retainability, PRB utilization, latency and packet loss trends.
- Missing-domain indicators and data-quality warnings.
- Drill-through to source evidence and reporting window.

### C — RAN forecast advisory
- Site/cell forecast versus actual trend.
- Ridge versus seasonal-naive holdout comparison.
- Forecast horizon, source-window end and model version.
- Advisory candidates above configured threshold.
- Explicit advisory-only and approval-required indicators.

### D — Inventory and site readiness
- Ordered, delivered and open PO quantities.
- Warehouse on-hand, reserved and available stock.
- Deployed quantities and BOM requirements.
- Item shortfall/excess and site BOM readiness.
- Reconciliation deltas, unresolved aliases and snapshot date.

### E — Energy and resilience
- Energy consumption by site/day and region.
- Power/energy anomalies and maintenance review queue.
- Data coverage and source unit.
- Future optimization scenarios clearly separated from measured outcomes.

### F — Field inspection and evidence
- Inspection count and review-required count by severity.
- Image usability flags and detector status.
- Human observation versus model-generated candidate shown separately.
- Evidence digest and capture reference where authorized.
- No safety certification or automatic work-order status.

### G — Data quality and model assurance
- Feed freshness, row counts, null rates, duplicate keys and rejected records.
- Model version, dataset revision, evaluation window and benchmark date.
- Forecast errors and anomaly false-alert burden where measured.
- Retrieval relevance, citation correctness and abstention metrics.
- CI status and evidence links.

## 3. KPI dictionary

| KPI | Definition / calculation | Qualification |
|---|---|---|
| Availability (%) | Available service time ÷ eligible monitored time × 100 | Use operator-approved service and exclusion definition |
| Accessibility (%) | Successful access attempts ÷ eligible access attempts × 100 | Counter definitions and aggregation differ by vendor/technology |
| Retainability (%) | Retained sessions ÷ eligible established sessions × 100 | Confirm denominator and abnormal-release exclusions |
| PRB utilization (%) | Used PRBs ÷ eligible PRBs × 100 for selected interval | Preserve DL/UL distinction and aggregation method |
| DL throughput (Mbps) | Downloaded bits ÷ eligible time ÷ 1,000,000 | State whether cell, user, bearer or session level |
| Latency (ms) | Defined percentile/mean of measured packet or service latency | Show measurement point and percentile |
| Packet loss (%) | Lost packets ÷ transmitted packets × 100 | Define direction, probe and time window |
| Energy (kWh/site/day) | Metered energy over reporting day | Meter coverage and meter type must be visible |
| Site BOM readiness (%) | Fulfilled required BOM quantity ÷ total required BOM quantity × 100 | Item weights and substitutions need approval |
| Available stock | On-hand quantity − reserved quantity | Keep unit of measure and snapshot date |
| Open PO quantity | Ordered quantity − confirmed delivered quantity | Apply approved cancellation/return semantics |
| Forecast coverage (%) | Eligible cells with valid forecast ÷ eligible cells × 100 | Missing forecasts are not healthy forecasts |
| Forecast MAE | Mean absolute error on held-out observations | Show target unit and test window |
| Anomaly alert burden | False alerts ÷ monitored site-days | Requires adjudicated alert labels |
| Inspection review required | Reports with unresolved human-review status | Not a count of confirmed defects |

Do not combine vendor-specific KPI counters until a reviewed metric dictionary defines their semantics and units.

## 4. Existing Project 13 API and export mapping

| Dashboard data | Existing Project 13 endpoint |
|---|---|
| Assurance summary | GET /api/v1/assurance/summary |
| Priority queue | GET /api/v1/assurance/priority-queue |
| Data quality | GET /api/v1/data-quality |
| Site operational readiness | GET /api/v1/sites/operational-readiness |
| RAN forecast advisories | GET /api/v1/ran/advisories |
| Inspection summary | GET /api/v1/inspections/site-summary |
| Inventory reconciliation | GET /api/v1/inventory/reconciliation |
| Inventory site readiness | GET /api/v1/inventory/site-readiness |
| Site priority export | GET /api/v1/powerbi/site-priority.csv |
| Combined site readiness export | GET /api/v1/powerbi/site-operational-readiness.csv |
| Inventory position export | GET /api/v1/powerbi/inventory-position.csv |
| Site readiness export | GET /api/v1/powerbi/site-readiness.csv |

The API uses bearer credentials and role-based access. Power BI CSV exports require analyst or admin access. Store credentials in an approved secret mechanism; never embed tokens in a PBIX, source file or browser code.

## 5. Visual and interaction standards

- Default view: enterprise summary, then region → site → cell/item drill-through.
- Show reporting date, time zone, source freshness and selected filters on every page.
- Use consistent units and explicit numerator/denominator definitions.
- Reserve warning colors for operator-approved thresholds.
- Distinguish actual, forecast, synthetic, public-benchmark and human-entered evidence.
- Show missing data as unknown/unavailable, not zero or healthy.
- Explain each risk score component in a tooltip or detail pane.
- Keep the executive view focused on decisions; move model diagnostics to the assurance page.

## 6. Release acceptance checklist

- [ ] KPI dictionary approved by RAN/TX/Core/Energy/Operations owners.
- [ ] Source freshness and coverage visible.
- [ ] Site and cell filters use governed canonical identifiers.
- [ ] Forecast and inspection outputs carry advisory / human-review labels.
- [ ] Data access uses least-privilege credentials.
- [ ] CSV exports checked for formula injection and sensitive fields.
- [ ] Reconciliation exceptions visible and not silently discarded.
- [ ] Dashboard numbers reconcile to API responses and source extracts.
- [ ] Synthetic demo mode visibly labelled.
