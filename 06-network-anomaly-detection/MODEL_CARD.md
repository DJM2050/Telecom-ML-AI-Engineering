# Model Card — Telecom KPI Anomaly Detection

## Intended use
Offline research and engineering evaluation of labeled telecom KPI telemetry. Outputs are advisory evidence for analyst review. Project 06 contains two distinct tracks: a canonical synthetic five-minute KPI pipeline benchmark and a native-schema public TelecomTS testbed benchmark.

## Out-of-scope use
Not validated for autonomous remediation, paging without human review, service-impact declarations, security incident attribution, capacity planning decisions, production SLAs, or live OSS/NMS/RIC integration. No network write path exists.

## Models
### Canonical KPI track
- Robust MAD: per-feature median and median absolute deviation estimated from normal training observations.
- Isolation Forest: unsupervised tree ensemble fitted only on the normal training partition.

### TelecomTS track
- Robust window MAD: maximum absolute robust z-score across numeric KPI summary and temporal features, fitted on normal training windows only.
- Isolation Forest: unsupervised ensemble fitted on normal training windows only.
- HistGradientBoosting: class-weighted supervised baseline fitted on labeled training windows from training source-scenario groups only.

The TelecomTS feature pipeline uses raw numeric KPI arrays only: distribution summaries, trend, first-difference measures, zero fraction, and ordered within-window segment statistics. It excludes text descriptions, anomaly type, troubleshooting tickets, QnA, and label-derived metadata.

## Public benchmark evidence
At pinned revision `1c2e38b09b1719eb31f85fab5a1dc5afdbf0b674`, one recorded source-group holdout evaluated 32,000 windows and 432 selected features. The supervised baseline achieved precision 0.6928, recall 0.9381, F1 0.7970, average precision 0.9381, and ROC-AUC 0.9758. Robust MAD and Isolation Forest achieved F1 0.0000 and 0.0905 respectively. See [TELECOMTS_BENCHMARK.md](TELECOMTS_BENCHMARK.md) and the [reproducible benchmark artifact](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50276844011/artifacts/17218056443).

A repeated-seed source-group sensitivity run is being executed separately; its aggregate mean and sample standard deviation must be reported before treating the single-split result as stable.

## Evaluation design
- Canonical synthetic benchmark: chronological 60/20/20 split; normal-only training; validation threshold calibration; event-level metrics.
- TelecomTS benchmark: deterministic stratified source-scenario group holdout; no source group crosses partitions. Unsupervised fitting uses normal training windows only; supervised fitting uses labeled training groups only. Thresholds are calibrated using normal validation windows at the configured target false-positive rate. Test groups are held out once per seed.

## Metrics
Precision, recall, F1, average precision, ROC-AUC, confusion counts, false alerts per 1,000 normal windows, and—only for the canonical event-labeled track—event recall and detection delay.

## Known limitations
- TelecomTS source-scenario groups are not independently identified sites or sessions. The split is not a future-time test, site-held-out evaluation, or session-held-out evaluation.
- The public testbed contains generated anomaly scenarios and does not represent multi-operator carrier telemetry.
- The 1% validation false-positive target does not guarantee the same test false-alert rate; the recorded supervised test result was 15.6 per 1,000 normal windows.
- TelecomTS metrics are window-level; stable event/session identifiers are unavailable for event recall or detection delay.
- Synthetic and public benchmark scores are not directly comparable.
- No confidence intervals, drift adaptation, streaming latency, alert correlation, or suppression policy is implemented yet.

## Human oversight
Thresholds, KPI normalization, event definitions, and any downstream operational action require approval by network performance and NOC owners. Model output is advisory only.
