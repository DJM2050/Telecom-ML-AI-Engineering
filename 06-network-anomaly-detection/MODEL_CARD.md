# Model Card — Telecom KPI Anomaly Detection

## Intended use
Offline analysis of labeled, timestamped telecom KPI telemetry to demonstrate anomaly-scoring methods, threshold calibration, and event-level evaluation. Intended for research, engineering evaluation, and supervised NOC analyst review.

## Out-of-scope use
Not validated for autonomous remediation, paging without human review, service-impact declarations, security incident attribution, capacity planning decisions, or production SLAs. No OSS/NMS/RIC integration or network write path exists.

## Models
- Robust MAD: per-feature median and median absolute deviation estimated from normal training observations; maximum absolute robust z-score across canonical KPIs.
- Isolation Forest: unsupervised tree ensemble fitted only on the normal training partition.

## Evaluation design
Chronological 60/20/20 partition. Training contains only normal observations. Thresholds are calibrated using normal validation scores at a configured target false-positive rate. The final test partition is not used for fitting or threshold selection.

## Metrics
Precision, recall, F1, average precision, ROC-AUC, confusion counts, false alerts per 1,000 normal samples, event recall, and mean detection delay in samples.

## Known limitations
- Synthetic benchmark behavior does not establish field performance.
- Input schema currently requires five canonical numeric KPI columns and binary labels.
- Event detection delay is expressed in samples.
- No confidence intervals, drift adaptation, streaming latency, alert correlation, or suppression policy is implemented.
- Results depend on sampling interval, KPI units, anomaly prevalence, event duration, and label quality.

## Human oversight
Thresholds, KPI normalization, event definitions, and any downstream operational action require approval by network performance and NOC owners. Model output is advisory only.
