# 06 — Telecom KPI Anomaly Detection

**Status: validated synthetic and public-data benchmark prototype.** The public TelecomTS run is reproducible from a pinned upstream revision and produces a provenance manifest and test predictions.

Project 06 maintains two separate evaluation tracks:

1. **Canonical KPI benchmark:** five-minute synthetic KPI telemetry with chronological partitions, normal-only fitting, validation threshold calibration, event-level metrics, and false-alert burden. This tests pipeline mechanics; it is not field evidence.
2. **TelecomTS public benchmark:** native 128-sample KPI windows from the public 5G testbed dataset. It uses numeric KPI arrays, within-window temporal features, source-scenario group holdout, and both unsupervised and supervised baselines. It does not force the dataset into the canonical CPU/memory/latency schema.

## Synthetic benchmark

```bash
python anomaly_detection.py
python -m pytest -q
```

## Labeled canonical KPI CSV

Required columns: timestamp, binary `is_anomaly`, and nonnegative numeric `cpu_pct`, `memory_pct`, `latency_ms`, `packet_loss_pct`, `throughput_mbps`. Optional `event_id` and `event_type` support event-level evaluation.

```bash
python anomaly_detection.py --input /path/to/labeled_kpis.csv --timestamp-col timestamp --label-col is_anomaly --target-fpr 0.01 --output-dir reports/operator_export
```

## TelecomTS public benchmark

See [TELECOMTS_BENCHMARK.md](TELECOMTS_BENCHMARK.md) for dataset provenance, license, pinned revision, exact feature policy, source-group split, measured results, and limitations.

```bash
python -m pip install huggingface_hub
python download_telecomts.py --dataset-revision <40-character-commit-sha> --output-dir data/telecomts
python telecomts_benchmark.py --input data/telecomts/telecomts.jsonl --dataset-revision <same-40-character-commit-sha> --download-manifest data/telecomts/download_manifest.json --output-dir reports/telecomts --seeds 53,101,202,303,404
```

The immutable Hub revision is mandatory. By default, five deterministic source-group holdout seeds are evaluated; use at least two unique seeds for a repeated-split sensitivity analysis. The downloader records each source file's SHA-256 and byte size, then records the combined input file's SHA-256 and byte size. The manifest and benchmark summary must carry the same revision. The upstream dataset is not stored in this repository.

## Public benchmark result

The pinned TelecomTS run evaluated 32,000 windows (1,235 anomalous; 30,765 normal) from 33 source-scenario files. The source-group split assigned 25 groups to training, four to validation, and four to test, with no group overlap. The feature pipeline retained 432 numeric features, including ordered within-window segment statistics.

| Model | Precision | Recall | F1 | Average precision | ROC-AUC | False alerts / 1,000 normal windows |
|---|---:|---:|---:|---:|---:|---:|
| Robust window MAD | 0.000 | 0.000 | 0.000 | 0.0187 | 0.0349 | 2.0 |
| Isolation Forest | 0.0728 | 0.1195 | 0.0905 | 0.0652 | 0.3390 | 57.2 |
| HistGradientBoosting (supervised) | 0.6928 | 0.9381 | 0.7970 | 0.9381 | 0.9758 | 15.6 |

The supervised baseline was trained on labeled training groups. Its threshold was calibrated against normal validation windows at a 1% target false-positive rate; the held-out test false-alert rate was higher (15.6 per 1,000 normal windows), indicating distribution shift. The unsupervised models were fitted only on normal training windows. Test metrics were computed once on held-out groups.

**Interpretation:** supervised learning materially outperformed the two generic unsupervised baselines on this labeled benchmark. The unsupervised results are weak and are retained as measured; they are not hidden or tuned against test labels.

## Interpretation boundaries

- The holdout is by source-scenario file, not independently identified network site, cell, subscriber, or session. It does not establish site/session generalization.
- Timestamp ranges overlap across distinct source groups. This is not a future-time forecasting or temporal deployment simulation.
- TelecomTS contains testbed scenarios, including generated anomaly cases and a reported over-the-air jamming anomaly. It is not representative of multi-operator carrier telemetry.
- Metrics are window-level. Stable event/session IDs are not available for event recall or detection-delay analysis.
- Public benchmark results are not carrier-grade accuracy, production deployment evidence, or proof of operator-wide generalization.
- Synthetic canonical KPI scores and TelecomTS scores are different tasks and must not be compared directly.

The benchmark artifact and exact dataset fingerprint are linked from [the portfolio validation report](../docs/VALIDATION_REPORT.md).
