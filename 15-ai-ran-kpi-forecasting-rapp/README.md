# Project 15 — AI-RAN KPI Forecasting and Advisory rApp Pattern

A reproducible, synthetic-data engineering pattern for forecasting cell-level RAN utilization and producing **advisory-only** policy candidates for engineer review.

## Scope and standards boundary

This project uses a versioned, KPM-style telemetry contract and an A1-inspired advisory output contract. These are portfolio schemas, not claims of full 3GPP/O-RAN specification conformance. There is no connection to an O-RAN Near-RT RIC, Non-RT RIC, E2 node, A1 interface, vendor EMS/NMS, or live network. No network configuration is changed.

## Pipeline

\`\`\`text
Synthetic cell KPIs
       |
       v
Contract and range validation
       |
       v
Site + cell isolated daily time-series features
       |
       v
Ridge forecast vs weekly seasonal-naive baseline
       |
       v
Held-out future-window evaluation
       |
       v
Next-window forecast + advisory candidate
       |
       v
Engineer review through Project 13 site-readiness context (no execution endpoint)
\`\`\`

## Input contract

See [KPM-style telemetry schema](schemas/kpm_input_v1.json). Required fields are \`site_id\`, \`cell_id\`, \`timestamp\`, \`prb_utilization_pct\`, \`dl_throughput_mbps\`, \`active_ues\`, and \`availability_pct\`. Each site/cell/timestamp pair must be unique and measurements must satisfy documented ranges.

The current forecasting baseline requires exactly one observation per site/cell per UTC day. A source adapter receiving 5-, 15-, or 60-minute KPMs must first create documented daily aggregates; the current \`lag_7\` and seasonal-naive baseline mean seven daily observations. Site and cell identifiers form a composite time-series key, so a reused cell ID at another site cannot contaminate its lag features or advisory IDs.

## Output contract

See [advisory policy candidate schema](schemas/a1_policy_candidate_v1.json). Each candidate is validated at runtime against a Pydantic model aligned with the versioned JSON Schema. It includes the source window, predicted metric, threshold, recommendation, advisory status, and mandatory human approval. The contract rejects executable status, missing approval, out-of-range predictions, and timestamps without timezone information. Project 13 consumes the synthetic candidates in its authenticated RAN-advisory endpoint and site-readiness overlay; the values remain advisory and do not change assurance scores or authorize actions. It is not an executable A1 policy.

## Run

From the repository root:

\`\`\`bash
python 15-ai-ran-kpi-forecasting-rapp/rapp_forecasting.py
python -m pytest -q 15-ai-ran-kpi-forecasting-rapp
\`\`\`

The default run generates deterministic synthetic daily data, compares a Ridge model against a weekly seasonal-naive baseline using a chronological holdout, and prints next-window advisory candidates.

## Evaluation

Metrics are computed only on a future holdout window. The baseline is reported alongside the model. Synthetic scores demonstrate code behavior and do not establish field accuracy, generalization to vendor counters, or operational benefit. For an operator pilot, replace the synthetic generator with an authorized, documented source adapter and retain site/time-aware splits.

## Limitations and next integration steps

- No real O-RAN interface implementation or RIC deployment.
- No closed-loop or autonomous control.
- No vendor-specific counter normalization.
- No public benchmark dataset is bundled; dataset licensing and provenance must be reviewed before adding one.
- Thresholds are illustrative and require radio-domain owner approval.
- Forecasts are not optimization commands.

The project is deliberately simulation-first and read-only.
