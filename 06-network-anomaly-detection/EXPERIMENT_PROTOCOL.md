# Project 06 Experiment Protocol

## Objective
Compare two unsupervised anomaly-scoring approaches under a time-ordered, normal-only training design.

## Fixed protocol
- Input is sorted by timestamp and validated for unique timestamps, finite nonnegative KPIs, and binary labels.
- Split: first 60% train, next 20% validation, final 20% test.
- Training must contain no labeled anomalies.
- Fit robust MAD and Isolation Forest on training only.
- For each model, choose the score threshold from normal validation observations at the configured target false-positive rate (default 1%).
- Evaluate the frozen model and threshold once on the future test partition.

## Reported measures
Precision, recall, F1, average precision, ROC-AUC, TP/FP/TN/FN, false alerts per 1,000 normal samples, event recall, and mean event detection delay in samples.

## Interpretation
The requested validation false-positive target is a calibration setting, not a guarantee of test-period false-alert rate. Report actual test false-alert burden. Compare models on the same rows and label definition. Never compare raw metrics across datasets with different sampling intervals, event definitions, or anomaly prevalence without qualification.

## Reproduction
```bash
python anomaly_detection.py --target-fpr 0.01
python -m pytest -q
```
