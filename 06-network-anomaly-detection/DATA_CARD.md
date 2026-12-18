# Data Card — Project 06

## Included data
The default demonstration generates deterministic synthetic five-minute KPI telemetry using a fixed seed. It contains CPU, memory, latency, packet loss, and throughput measurements plus binary anomaly labels, event IDs, and event types. The first 60% of the generated timeline is anomaly-free by design.

No third-party dataset files are included or redistributed.

## External datasets considered
| Dataset | Domain | Use boundary |
|---|---|---|
| [TelecomTS](https://huggingface.co/datasets/AliMaatouk/TelecomTS) | 5G testbed observability; 32k windows, 128 samples/window, 18 channels | Dataset card declares MIT; native JSONL adapter and pinned public-data benchmark implemented. 32,000 windows evaluated at revision 1c2e38b09b1719eb31f85fab5a1dc5afdbf0b674; source-scenario group holdout only, not site/session or future-time validation. |
| [SpotLight](https://github.com/netsys-edinburgh/SpotLight) | Open RAN radio, platform, and network KPIs | Sample files and schemas are public; full dataset is hosted externally; verify current terms before use. |
| [5G-NIDD](https://netslab.ucd-cs.ie/netslab-datasets/5g-nidd-dataset/) | 5G network-flow intrusion detection | Security/traffic classification, not directly comparable to RAN KPI performance anomalies. |
| [Ericsson EON1-Cell-U](https://github.com/EricssonResearch/eon) | 15-minute KPI anomaly time series | CC BY-NC-ND 4.0; linked for reference only, not bundled or transformed here. |

## TelecomTS adapter policy
- Provenance: \`AliMaatouk/TelecomTS\`, declared MIT; retain citation and exact upstream revision.
- Labels: \`anomalies.exists\`; validate agreement with \`labels.anomaly_present\`.
- Features: numeric raw KPI arrays only. Exclude descriptions, statistics, QnA, anomaly type and troubleshooting text.
- Split: deterministic stratified source-scenario group holdout (25 train, four validation, four test groups in the recorded run). Source-file scenario groups are not stable site/session identifiers; timestamp ranges overlap across groups.
- Evaluation: window-level metrics only; no event recall/delay without stable event IDs. The recorded supervised HistGradientBoosting baseline achieved F1 0.797 and ROC-AUC 0.976 on one held-out group split; repeated-seed sensitivity evaluation is underway.
- Dataset is not downloaded or committed; CI uses generated fixtures to test adapter behavior.

## Provenance requirements
Record source URL and immutable revision, license, access date, temporal coverage, sampling interval, KPI units, label semantics, anomaly prevalence, preprocessing, split boundaries, and exclusions. Do not publish data or derived artifacts unless applicable terms permit it.

## Synthetic-data caveat
Synthetic data validates implementation and test harness mechanics. It does not represent a carrier's operational distribution, establish model accuracy, or support claims of financial or service-quality improvement.
