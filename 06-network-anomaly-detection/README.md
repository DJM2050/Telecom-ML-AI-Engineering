# 06 — Telecom KPI Anomaly Detection

**Status: Implemented; CI validation pending.**

Leakage-aware anomaly detection for telecom KPI time series. It compares a robust median/MAD detector with a one-class Isolation Forest, calibrates thresholds using normal validation observations, and evaluates on a later untouched test window.

## Evaluation protocol

1. Chronological 60/20/20 train/validation/test split.
2. First 60% is normal-only and is the only data used to fit detectors.
3. Thresholds are calibrated from normal validation scores at a configurable target false-positive rate.
4. Final metrics are calculated on the future test partition only.

Reported metrics: precision, recall, F1, average precision, ROC-AUC, confusion counts, false alerts per 1,000 normal samples, event-level recall, and mean detection delay in samples.

## Run

```bash
python -m pip install -r ../requirements.txt
python anomaly_detection.py
python -m pytest -q
```

Outputs: `reports/latest/benchmark_summary.json`, `test_predictions.csv`, and deterministic `synthetic_telemetry.csv`. CI also runs the full CLI benchmark and publishes these files as the `project-06-anomaly-benchmark-*` workflow artifact for 30 days.

## Bring a labeled KPI CSV

Required columns: timestamp, binary `is_anomaly`, and nonnegative numeric `cpu_pct`, `memory_pct`, `latency_ms`, `packet_loss_pct`, `throughput_mbps`. Optional `event_id` and `event_type` support event-level evaluation.

```bash
python anomaly_detection.py --input /path/to/labeled_kpis.csv --timestamp-col timestamp --label-col is_anomaly --target-fpr 0.01 --output-dir reports/operator_export
```

Vendor counters must be mapped to canonical columns with documented units and reviewed preprocessing. The loader does not infer units or fuzzy-match fields.

## Public dataset references and boundaries

- [TelecomTS](https://huggingface.co/datasets/AliMaatouk/TelecomTS): 5G testbed observability/KPI windows with anomaly labels; dataset card states MIT. Its schema is windowed and multimodal, so conversion requires a documented adapter.
- [SpotLight](https://github.com/netsys-edinburgh/SpotLight): Open RAN radio, platform, and network KPI sample data and schemas; full release is linked by its maintainers. Verify current terms before use.
- [5G-NIDD](https://netslab.ucd-cs.ie/netslab-datasets/5g-nidd-dataset/): labeled 5G network-flow intrusion data. This is a security/traffic classification problem, not the same task as RAN performance KPI anomaly detection.
- [Ericsson EON1-Cell-U](https://github.com/EricssonResearch/eon): 15-minute KPI anomaly series. Upstream license is CC BY-NC-ND 4.0; this repository does not bundle, modify, or redistribute its data.

No external dataset is committed by this project. Public benchmark results must retain provenance, license, sampling interval, units, label definition, and preprocessing. Never compare scores across incompatible datasets as if they were directly comparable.

## Limitations

Synthetic data validates code paths, not carrier-grade accuracy. The current detectors are offline batch models: no streaming, paging, OSS/NMS integration, or network-control actions. Detection delay is expressed in samples; convert to time only when the source sampling interval is known. A 1% validation false-positive target is not a guarantee of the same future false-positive rate. Domain owners must approve thresholds and alert suppression.
