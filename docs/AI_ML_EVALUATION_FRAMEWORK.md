# Telecom AI/ML Evaluation and Model Assurance Framework

This framework standardizes how the portfolio reports model performance. It does not manufacture a single score across unrelated tasks. Every result must be tied to a dataset, split, baseline, model version, metric definition and intended decision.

## 1. Required experiment record

| Field | Required content |
|---|---|
| Dataset identity | Name, source URL, license, revision or snapshot hash |
| Provenance | Synthetic / public / authorized operational; collection and extraction dates |
| Coverage | Sites/cells/devices, time span, sampling interval, geography where permitted |
| Schema | Feature names, units, counter definitions, timezone, missing-value semantics |
| Split design | Chronological, site-group, cell-group or source-scenario-group split; leakage rationale |
| Baseline | Naive, seasonal-naive, rule-based or simple statistical baseline |
| Model | Algorithm, hyperparameters, feature set, random seed and software versions |
| Metrics | Metric definitions, averaging method, confidence intervals or repeated-seed variation |
| Error analysis | False positives, false negatives, drift, subgroup and worst-case performance |
| Decision boundary | Intended user, threshold owner, actionability and human review requirement |
| Reproduction | Command, configuration, artifact path and commit SHA |

## 2. Evaluation by problem type

### Forecasting — Projects 03 and 15

- Use chronological holdouts or rolling-origin evaluation; never randomly shuffle time-series rows.
- Keep site/cell series isolated; calculate lag and rolling features within each series.
- Compare against persistence and seasonal-naive baselines before claiming model value.
- Report MAE and RMSE in the target unit; add WAPE or sMAPE only with documented zero/near-zero handling.
- Report error by site, cell, forecast horizon and load regime.
- Evaluate prediction intervals and calibration before using forecasts for capacity decisions.
- Project 15 currently requires one observation per site/cell per UTC day. Higher-frequency KPM data needs documented aggregation and a separately validated contract.

### Classification and fault prediction — Projects 02 and 07

- Use class-aware and time-aware splits; group correlated events from the same incident/site where appropriate.
- Report per-class precision, recall and F1, macro-F1, PR-AUC, confusion matrix and calibration.
- Report recall at a defined false-alert budget or precision target; accuracy alone is insufficient for rare faults.
- Evaluate alert lead time, duplicate-alert burden and performance by equipment/vendor/site cohort where data supports it.
- Select thresholds on validation data, not the final test set.

### Anomaly detection — Project 06

- Train unsupervised detectors on an explicitly defined normal-only partition where applicable.
- Calibrate thresholds on validation data and freeze them before test evaluation.
- Report event-level precision/recall, PR-AUC where labels permit, false alerts per site-day, event recall and detection delay.
- Document window length, stride, feature construction and event-to-window label mapping.
- Preserve public benchmark revision and checksum; do not claim generalization across sites or sessions from source-scenario grouping alone.

**Current documented TelecomTS result:** 32,000 windows and 432 numeric/temporal features; supervised HistGradientBoosting F1 0.797 and recall 0.938 on held-out source-scenario groups. This is a dataset-specific benchmark result, not a live network result or site/session/future-time generalization claim. See [Project Status](PROJECT_STATUS.md) and [External Benchmark Review](EXTERNAL_BENCHMARK_REVIEW.md).

### Retrieval and RAG — Project 08

- Maintain a curated query set with expected source documents and answerability labels.
- Report Recall@k, MRR, nDCG@k, citation/source correctness, abstention precision/recall and hard-negative behavior.
- Test authorization before ranking: unauthorized documents must never enter the scoring corpus.
- Test prompt-injection quarantine, stale/expired content, version conflicts and source-hash integrity.
- Track latency and resource cost separately from relevance.
- Do not report answer-generation quality while the service is extractive and has no LLM generation layer.

### Computer vision — Projects 16 and 17

- Split by site/tower and capture session, not random image rows, to reduce leakage.
- Report per-class precision/recall, confusion matrix and mAP at stated IoU thresholds for detection models.
- Review false negatives with competent engineering SMEs; report performance by distance, viewpoint, lighting and image quality.
- Include image rejection rate, calibration and human-review workload.
- Keep synthetic visual-pattern performance separate from real-image field performance.
- Never equate a visual model output with structural, electrical, RF or climbing-safety certification.

### Energy and optimization — Project 05 and future extensions

- Compare energy forecasts with seasonal/statistical baselines and report MAE/RMSE by site and operating condition.
- Normalize consumption by relevant service/traffic measures only when denominators are valid and consistently measured.
- For optimization studies, report constraints, baseline operating conditions, service-quality guardrails and counterfactual assumptions.
- Do not claim energy savings from simulation alone; savings require an approved controlled measurement design.

### Risk scoring and operations workflows — Projects 09–11

- Publish each score component, weight, threshold, missing-data rule and sensitivity analysis.
- Treat weights as illustrative until approved by domain owners.
- Test deny-by-default behavior, requester/approver separation, approval quorum, change-window enforcement, rollback presence, idempotency and audit-chain verification.
- Measure review time and alert burden only from representative, approved operational studies.

## 3. Portfolio-wide quality gates

| Gate | Check | Required outcome |
|---|---|---|
| Data integrity | Schema, range, duplicate, timezone, unit and provenance checks | Invalid data rejected or explicitly quarantined |
| Leakage control | Time/site/cell/source-group separation | No target leakage across train/validation/test |
| Baseline adequacy | Naive or rule-based baseline | Meaningful model comparison |
| Metric integrity | Correct averaging, class balance and metric definitions | Reproducible, decision-relevant metrics |
| Robustness | Missingness, drift, outliers and subgroup analysis | Failure modes visible |
| Security | Input validation, access controls, secrets, injection and export safety | No unsafe trust of data or model output |
| Human oversight | Clear owner, review status and escalation path | No autonomous high-impact action |
| Reproducibility | Fixed config, versions, seed, command and artifact | Independent rerun possible |

## 4. Reporting template

For each model, publish purpose, dataset provenance/license/time coverage, split strategy, baseline, model/configuration, metrics with units, failure analysis, operational boundary, reproduction command, commit SHA and artifact link.

## 5. Prohibited claims

Do not claim production readiness, carrier-grade accuracy, cost savings, SLA improvement, field safety, autonomous optimization or O-RAN conformance without direct, reproducible evidence and the relevant operator approvals.
