# Project 06 Experiment Protocol

## Canonical five-minute KPI benchmark
- Validate unique timestamps, finite nonnegative KPIs, and binary labels.
- Split chronologically 60/20/20.
- Fit robust MAD and Isolation Forest on normal-only training.
- Calibrate thresholds on normal validation samples at the configured target false-positive rate.
- Evaluate once on the future test partition.

## TelecomTS public benchmark
- Parse the upstream JSONL schema without converting radio KPIs into unrelated canonical KPI fields.
- Derive window features only from numeric raw KPI arrays: mean, standard deviation, min, max, q10, q50, q90, and linear trend.
- Exclude descriptions, statistics, QnA, anomaly type, and troubleshooting tickets from model inputs.
- Validate agreement between \`anomalies.exists\` and \`labels.anomaly_present\`.
- Sort by \`start_time\`, split by distinct start-time boundaries at 60% and 80%, and purge windows crossing either boundary.
- Fit only on normal training windows; calibrate on normal validation windows; evaluate on the untouched future test windows.
- Report window-level metrics. The documented schema lacks stable site/session IDs, so this is not a site/session group holdout.

## Reported measures
Canonical benchmark: precision, recall, F1, average precision, ROC-AUC, TP/FP/TN/FN, false alerts per 1,000 normal samples, event recall, and mean event detection delay.

TelecomTS benchmark: precision, recall, F1, average precision, ROC-AUC, TP/FP/TN/FN, and false alerts per 1,000 normal windows. Event-level metrics are omitted.

## Interpretation
The validation false-positive target is a calibration setting, not a guarantee of future false-positive rate. Report actual test false-alert burden. Do not compare scores across different datasets, sampling intervals, feature spaces, or anomaly definitions without qualification.

## Reproduction
\`\`\`bash
python anomaly_detection.py --target-fpr 0.01
python -m pytest -q
python telecomts_benchmark.py --input /path/to/telecomts.jsonl --dataset-revision <immutable-hub-commit>
\`\`\`
