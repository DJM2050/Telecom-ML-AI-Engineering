# TelecomTS public-data benchmark

## Dataset and provenance

- Dataset: [AliMaatouk/TelecomTS](https://huggingface.co/datasets/AliMaatouk/TelecomTS)
- Declared upstream license: MIT; verify the license and contents at the exact revision downloaded.
- Dataset card: 32,000 windows, 128 samples per window, 18 KPI channels, and 11 anomaly types. The card describes ten synthetic anomaly types and one over-the-air jamming anomaly.
- The published dataset exposes one `train` split. This project does not treat that label as a benchmark train/test split.
- Citation: Feng et al., *TelecomTS: A Multi-Modal Observability Dataset for Time Series and Language Analysis*, arXiv:2510.06063 (2025), https://arxiv.org/abs/2510.06063.

The upstream dataset is not mirrored or committed to this repository. Use the downloader below to retrieve a specific immutable revision, combine the upstream JSONL files without loading them into memory, and generate a source-file and combined-file SHA-256 manifest.

## Revision-pinned download

Install the optional dependency:

```bash
python -m pip install huggingface_hub
```

Recommended immutable revision (upstream commit dated May 27): `1c2e38b09b1719eb31f85fab5a1dc5afdbf0b674`. The revision includes the published `chunked.jsonl` scenario files. Confirm the upstream dataset card and license at the selected revision before use. You can use this pinned revision or another full 40-character SHA from the dataset history, then run:

```bash
python download_telecomts.py --dataset-revision <40-character-commit-sha> --output-dir data/telecomts
```

This downloads only files matching `**/chunked.jsonl` from the selected revision, concatenates them in deterministic path order, and writes:

- `data/telecomts/telecomts.jsonl` — combined input for the benchmark.
- `data/telecomts/download_manifest.json` — dataset ID, declared license, pinned revision, source file paths/sizes/hashes, and combined-file size/hash.

The downloaded snapshot remains in the Hugging Face cache. The dataset itself and generated report files must remain untracked; do not upload them to Git.

Run the benchmark:

```bash
python telecomts_benchmark.py --input data/telecomts/telecomts.jsonl --dataset-revision <same-40-character-commit-sha> --download-manifest data/telecomts/download_manifest.json --output-dir reports/telecomts
```

The benchmark records the revision, combined input SHA-256 and byte size. Confirm that the revision in the download manifest matches the CLI argument before publishing results.

## Feature and label policy

- Labels come from `anomalies.exists`; when `labels.anomaly_present` is present it must agree.
- Features are derived only from numeric arrays in raw `KPIs`: mean, standard deviation, minimum, maximum, 10th/50th/90th percentiles, linear trend, zero fraction, mean absolute first difference, first-difference standard deviation, and ordered mean/std/min/max statistics for up to four within-window segments.
- Natural-language descriptions, `statistics`, QnA, anomaly type, troubleshooting tickets, and other label-derived metadata are excluded from model features.
- Missing feature values are imputed using per-feature medians calculated from normal training windows only.
- Features with more than 50% missing values in the normal training partition are excluded. The recorded run retained 432 numeric features.
- At least three numeric KPI channels are required per window.

## Split and evaluation policy

A deterministic stratified five-fold source-scenario group split is used. The recorded run used 25 distinct source groups for training, four for validation, and four for test (33 groups total); no source group appears in more than one partition. The fixed seed is recorded in the benchmark summary. This split is intentionally group-based because adjacent windows within one source scenario should not be scattered across partitions.

Unsupervised models (robust window MAD and Isolation Forest) are fitted only on normal training windows. The supervised HistGradientBoosting classifier is fitted on labeled training windows from training groups only. Each model's decision threshold is calibrated using only normal validation windows at a 1% target false-positive rate. The held-out test partition is used once for final window-level metrics.

The source-file scenario groups are not stable site/session identifiers. Time ranges overlap across different groups, so this is not a chronological future-time test, site-held-out evaluation, or session-held-out evaluation. Event recall and detection delay are omitted because stable event IDs are not present in the documented schema.

## Recorded public benchmark result

- Run date: 18 December 2026.
- Dataset revision: `1c2e38b09b1719eb31f85fab5a1dc5afdbf0b674`.
- Combined input: 1,028,849,101 bytes; SHA-256 `30e91a8384d85abdd9a897fc433f36f7f7933d9a9a86d82e1561daae6eee7f53`.
- Windows: 32,000 total; 1,235 anomalous and 30,765 normal.
- Test partition: 6,239 windows; 226 anomalous and 6,013 normal.
- Selected features: 432.
- Source-group counts: 33 total; 25 train, four validation, four test.

| Model | Precision | Recall | F1 | Average precision | ROC-AUC | TP | FP | TN | FN | False alerts / 1,000 normal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Robust window MAD | 0.0000 | 0.0000 | 0.0000 | 0.0187 | 0.0349 | 0 | 12 | 6,001 | 226 | 2.0 |
| Isolation Forest | 0.0728 | 0.1195 | 0.0905 | 0.0652 | 0.3390 | 27 | 344 | 5,669 | 199 | 57.2 |
| HistGradientBoosting (supervised) | 0.6928 | 0.9381 | 0.7970 | 0.9381 | 0.9758 | 212 | 94 | 5,919 | 14 | 15.6 |

The supervised model materially outperformed the unsupervised baselines on this held-out source-group benchmark. The target validation false-positive rate was 1%; the supervised test false-alert rate was 15.6 per 1,000 normal windows, so validation calibration did not fully transfer to unseen source groups. No test-set threshold tuning was performed.

## Interpretation boundaries

TelecomTS is public 5G testbed evidence, not a representative multi-operator carrier dataset. Its card describes synthetic anomaly scenarios as well as an over-the-air jamming anomaly. Report sample counts, the exact dataset revision, input file SHA-256, label prevalence, temporal coverage, purged-window count, and metrics together. Do not claim carrier-grade accuracy, production deployment, or operator-wide generalization from this benchmark.

This benchmark is separate from Project 06's five-minute synthetic KPI benchmark. The two tasks use different KPI channels, feature spaces, sampling intervals, and anomaly definitions; their scores must not be compared directly.
