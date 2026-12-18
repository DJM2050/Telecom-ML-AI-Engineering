# Data Card — Project 06

## Included data
The default demonstration generates deterministic synthetic five-minute KPI telemetry using a fixed seed. It contains CPU, memory, latency, packet loss, and throughput measurements plus binary anomaly labels, event IDs, and event types. The first 60% of the generated timeline is anomaly-free by design; later partitions contain contiguous injected events.

No third-party dataset files are included or redistributed.

## External datasets considered
| Dataset | Domain | Use boundary |
|---|---|---|
| TelecomTS | 5G testbed observability and time-series KPI windows | Dataset card states MIT; schema is windowed/multimodal and requires a separately validated adapter |
| SpotLight | Open RAN radio, platform, and network KPIs | Sample files and schemas are public; full dataset is hosted externally; verify current terms before use |
| 5G-NIDD | 5G network-flow intrusion detection | Security/traffic classification, not directly comparable to RAN KPI performance anomalies |
| Ericsson EON1-Cell-U | 15-minute KPI anomaly time series | CC BY-NC-ND 4.0; linked for reference only, not bundled or transformed here |

## Provenance requirements for external data
Record source URL and version, license, access date, citation, temporal coverage, sampling interval, KPI units, label semantics, anomaly prevalence, preprocessing, and any exclusions. Do not publish data or derived artifacts unless the applicable license permits it.

## Synthetic-data caveat
Synthetic data validates the implementation and test harness. It does not represent a carrier's operational distribution, establish model accuracy, or support claims of financial or service-quality improvement.
