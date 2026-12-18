# 06 — Telecom KPI Anomaly Detection

**Status: validated synthetic benchmark; public TelecomTS adapter implemented, real-data run not yet recorded.**

Leakage-aware anomaly detection with two explicitly separated evaluation tracks:

1. **Canonical KPI benchmark:** robust median/MAD and Isolation Forest on five-minute canonical KPI telemetry, with chronological 60/20/20 partitions, normal-only fitting, validation threshold calibration, event recall, and false-alert burden.
2. **TelecomTS benchmark:** native 128-sample radio/network KPI windows, numeric channel summaries, purged chronological holdout, normal-only fitting, and window-level metrics. No forced mapping into CPU/memory/latency fields.

## Synthetic benchmark

\`\`\`bash
python anomaly_detection.py
python -m pytest -q
\`\`\`

## Labeled canonical KPI CSV

Required columns: timestamp, binary \`is_anomaly\`, and nonnegative numeric \`cpu_pct\`, \`memory_pct\`, \`latency_ms\`, \`packet_loss_pct\`, \`throughput_mbps\`. Optional \`event_id\` and \`event_type\` support event-level evaluation.

\`\`\`bash
python anomaly_detection.py --input /path/to/labeled_kpis.csv --timestamp-col timestamp --label-col is_anomaly --target-fpr 0.01 --output-dir reports/operator_export
\`\`\`

## TelecomTS public benchmark

See [TELECOMTS_BENCHMARK.md](TELECOMTS_BENCHMARK.md) for provenance, dataset preparation, feature policy, split design, and limitations.

\`\`\`bash
python -m pip install huggingface_hub
python download_telecomts.py --dataset-revision <40-character-commit-sha> --output-dir data/telecomts
python telecomts_benchmark.py --input data/telecomts/telecomts.jsonl --dataset-revision <same-40-character-commit-sha> --download-manifest data/telecomts/download_manifest.json --output-dir reports/telecomts
\`\`\`

The immutable Hub revision is mandatory. The downloader records each source file's SHA-256 and byte size, then records the combined input file's SHA-256 and byte size. The download manifest and benchmark summary must carry the same revision. Outputs: \`benchmark_summary.json\`, \`test_predictions.csv\`, and \`feature_manifest.json\`. The upstream 1.27 GB dataset is not stored in this repository or fetched by CI.

## Interpretation

Synthetic metrics validate implementation mechanics only. TelecomTS results, when run, will be public testbed evidence, not carrier-wide or production validation. The documented schema lacks stable site/session IDs, so the public adapter performs a purged global time split and explicitly does not claim site/session independence. See [DATA_CARD.md](DATA_CARD.md), [EXPERIMENT_PROTOCOL.md](EXPERIMENT_PROTOCOL.md), and [TELECOMTS_BENCHMARK.md](TELECOMTS_BENCHMARK.md).
