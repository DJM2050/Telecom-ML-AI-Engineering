# Project 06 Experiment Protocol

## Canonical five-minute KPI benchmark
- Validate unique timestamps, finite nonnegative KPIs, and binary labels.
- Split chronologically 60/20/20.
- Fit robust MAD and Isolation Forest on normal-only training.
- Calibrate thresholds on normal validation samples at the configured target false-positive rate.
- Evaluate once on the future test partition.

## TelecomTS public benchmark
- Download an immutable upstream revision and preserve per-source and combined SHA-256 fingerprints.
- Parse the upstream JSONL schema without converting radio KPIs into unrelated canonical KPI fields.
- Derive features only from numeric raw KPI arrays: distribution summaries, trend, zero fraction, first-difference measures, and up to four ordered within-window segments.
- Exclude descriptions, statistics, QnA, anomaly type, troubleshooting tickets, and label-derived metadata from model inputs.
- Validate agreement between `anomalies.exists` and `labels.anomaly_present`.
- Use a deterministic stratified source-scenario group holdout. No source group may appear in more than one partition.
- Fit unsupervised models on normal training windows only. Fit supervised models on labeled training windows from training groups only.
- Calibrate each model threshold using normal validation windows at the configured target false-positive rate.
- Evaluate on held-out source groups. Use at least two unique seeds; the default workflow uses five seeds (53, 101, 202, 303, 404).
- Report per-seed splits and metrics, plus mean, sample standard deviation, minimum, and maximum across repeated group assignments.
- Report window-level metrics only. The documented schema lacks stable site/session IDs, so this is not a site/session holdout or future-time test.

## Reported measures
Canonical benchmark: precision, recall, F1, average precision, ROC-AUC, TP/FP/TN/FN, false alerts per 1,000 normal samples, event recall, and mean event detection delay.

TelecomTS benchmark: precision, recall, F1, average precision, ROC-AUC, TP/FP/TN/FN, and false alerts per 1,000 normal windows. Event-level metrics are omitted.

## Interpretation
The validation false-positive target is a calibration setting, not a guarantee of future false-positive rate. Report actual test false-alert burden. Repeated source-group splits measure sensitivity to group assignment, not independent site/session or operator generalization. Do not compare scores across different datasets, sampling intervals, feature spaces, or anomaly definitions without qualification.

## Reproduction
```bash
python anomaly_detection.py --target-fpr 0.01
python -m pytest -q
python telecomts_benchmark.py --input /path/to/telecomts.jsonl --dataset-revision <immutable-hub-commit> --seeds 53,101,202,303,404
```
