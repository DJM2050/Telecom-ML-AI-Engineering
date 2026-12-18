# Project 15 — AI-RAN KPI Forecasting and Advisory rApp Pattern

A reproducible, synthetic-data engineering pattern for forecasting cell-level RAN utilization and producing **advisory-only** policy candidates for engineer review.

## Scope and standards boundary

This project uses a versioned, KPM-style telemetry contract and an A1-inspired advisory output contract. These are portfolio schemas, not claims of full 3GPP/O-RAN specification conformance. There is no connection to an O-RAN Near-RT RIC, Non-RT RIC, E2 node, A1 interface, vendor EMS/NMS, or live network. No network configuration is changed.

## Pipeline

```text
Synthetic cell KPIs
       |
       v
Contract and range validation
       |
       v
Time-ordered lag/rolling features
       |
       v
Ridge forecast vs seasonal-naive baseline
       |
       v
Held-out future-window evaluation
       |
       v
Next-window forecast + advisory candidate
       |
       v
Engineer review (no execution endpoint)
```

## Input contract

See [KPM-style telemetry schema](schemas/kpm_input_v1.json). Required fields are `site_id`, `cell_id`, `timestamp`, `prb_utilization_pct`, `dl_throughput_mbps`, `active_ues`, and `availability_pct`. Each cell/timestamp pair must be unique and measurements must satisfy documented ranges.

## Output contract

See [advisory policy candidate schema](schemas/a1_policy_candidate_v1.json). Each candidate includes the source window, predicted metric, threshold, recommendation, advisory status, and mandatory human approval. It is not an executable A1 policy.

## Run

From the repository root:

```bash
python 15-ai-ran-kpi-forecasting-rapp/rapp_forecasting.py
python -m pytest -q 15-ai-ran-kpi-forecasting-rapp
```

The default run generates deterministic synthetic data, compares a Ridge model against a seasonal-naive baseline using a chronological holdout, and prints next-window advisory candidates.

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
