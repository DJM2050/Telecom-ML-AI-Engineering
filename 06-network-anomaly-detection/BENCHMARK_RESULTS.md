# Project 06 — Synthetic Benchmark Results

**Execution:** GitHub Actions run [50250956960](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50250956960)  
**Commit:** `439037515185bbc2584df28c3104bd63c62cd521`  
**Runtime:** Python 3.11

## Dataset and protocol

| Item | Value |
|---|---:|
| Synthetic observations | 2,400 |
| Training observations | 1,440 |
| Validation observations | 480 |
| Test observations | 480 |
| Training anomalies | 0 |
| Validation anomalies | 56 |
| Test anomalies | 56 |
| Test anomaly events | 2 |
| Threshold calibration target | 1% validation false-positive rate |

Models were fit on the normal-only training partition. Thresholds were calibrated on normal validation scores. Test data was held out until final evaluation.

## Test-set results

| Metric | Robust MAD | Isolation Forest |
|---|---:|---:|
| Precision | 0.9825 | 0.9483 |
| Recall | 1.0000 | 0.9821 |
| F1 | 0.9912 | 0.9649 |
| Average precision | 1.0000 | 0.9630 |
| ROC-AUC | 1.0000 | 0.9968 |
| True positives | 56 | 55 |
| False positives | 1 | 3 |
| True negatives | 423 | 421 |
| False negatives | 0 | 1 |
| False alerts / 1,000 normal samples | 2.36 | 7.08 |
| Event recall | 1.0000 (2/2) | 1.0000 (2/2) |
| Mean detection delay | 0 samples | 0 samples |

## Interpretation

On this deterministic synthetic dataset, the robust MAD detector produced fewer false positives and slightly higher recall than Isolation Forest at the selected validation threshold. Both methods detected both labeled test events.

**These are software-pipeline demonstration results, not a carrier benchmark.** The generated anomaly patterns are intentionally injected and separable from the generated baseline. The near-perfect scores must not be interpreted as evidence of production accuracy, generalization to live RAN counters, reduced NOC workload, or service improvement.

The 1% value is a validation calibration target, not a guarantee of the test-period false-positive rate. Test false-alert burden is reported separately.

## Reproduce

```bash
python anomaly_detection.py --target-fpr 0.01 --output-dir reports/latest
python -m pytest -q
```

The CI workflow publishes the summary JSON, test predictions, and synthetic input as the [Project 06 benchmark artifact](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50250956960/artifacts/17205717631).
