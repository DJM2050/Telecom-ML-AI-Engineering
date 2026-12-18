# TelecomTS public-data benchmark

## Dataset and provenance

- Dataset: [AliMaatouk/TelecomTS](https://huggingface.co/datasets/AliMaatouk/TelecomTS)
- Declared license: MIT (verify the upstream dataset card and license at the revision actually downloaded).
- Dataset card: 32,000 windows, 128 samples per window, 18 KPI channels, and 11 anomaly types; it reports 10 synthetic anomaly types and one real over-the-air jamming anomaly.
- Published data is a single \`train\` split. This project does not treat that label as a benchmark train/test split.
- Citation: Feng et al., *TelecomTS: A Multi-Modal Observability Dataset for Time Series and Language Analysis*, arXiv:2510.06063 (2025), https://arxiv.org/abs/2510.06063.

The repository does not download, mirror, or commit the 1.27 GB upstream dataset. Obtain it from Hugging Face under its current terms, retain the upstream attribution, and record the immutable dataset revision used for any published result.

## Download / prepare locally

The upstream dataset card documents JSONL files named \`chunked.jsonl\`. With the optional Hugging Face Datasets package:

\`\`\`bash
python -m pip install datasets
python -c "from datasets import load_dataset; d=load_dataset('AliMaatouk/TelecomTS', data_files={'full':'**/chunked.jsonl'})['full']; d.to_json('telecomts.jsonl')"
\`\`\`

Then run from this directory. The revision must be the full 40-character commit SHA from the Hugging Face dataset history, not \`main\` or a movable tag:

\`\`\`bash
python telecomts_benchmark.py --input /path/to/telecomts.jsonl --dataset-revision <40-character-commit-sha> --output-dir reports/telecomts
\`\`\`

The loader is local-file only. It accepts JSONL and does not silently download large data. The output records the immutable Hub revision, input-file byte size, and a streaming SHA-256 digest so results can be tied to the exact local data file without loading 1.27 GB into memory.

## Feature and label policy

- Labels come from \`anomalies.exists\`; when \`labels.anomaly_present\` is present it must agree.
- Features are computed only from numeric arrays in raw \`KPIs\`: mean, standard deviation, minimum, maximum, 10th/50th/90th percentiles, and linear trend per KPI channel.
- Natural-language descriptions, \`statistics\`, QnA, anomaly type, troubleshooting tickets, and other label-derived metadata are excluded from model features.
- Missing feature values are imputed using medians computed from normal training windows only.
- At least three numeric KPI channels are required per window.

## Split and evaluation policy

A global chronological 60/20/20 split is built from distinct \`start_time\` values. Any window crossing a temporal boundary is purged. Models are fitted only on normal windows in the first partition. Thresholds are calibrated using normal windows in the validation partition at the requested false-positive target. The final partition is used once for window-level metrics.

The documented schema does not provide a stable site/session identifier. Consequently, this is not a site-held-out or session-held-out evaluation. The dataset's windows may represent distinct scenarios; the adapter does not claim group independence. Event recall and detection delay are omitted because stable event IDs are not part of the documented schema.

## Interpretation boundaries

TelecomTS is valuable public testbed evidence, but it is not a representative multi-operator carrier dataset. Its card describes synthetic anomaly scenarios as well as a real jamming anomaly. Report sample counts, the exact dataset revision, input file SHA-256, label prevalence, temporal coverage, purged-window count, and metrics together. Do not claim carrier-grade accuracy, production deployment, or operator-wide generalization from this benchmark.

This benchmark is separate from Project 06's five-minute synthetic KPI benchmark. The two tasks use different KPI channels, feature spaces, sampling intervals, and anomaly definitions; their scores must not be compared directly.
