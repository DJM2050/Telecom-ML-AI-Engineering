# External Benchmark Review

**Review date:** 18 December 2026  
**Repository reviewed:** [DJM2050/Telecom-ML-AI-Engineering](https://github.com/DJM2050/Telecom-ML-AI-Engineering)

## Executive assessment

The portfolio already has a useful breadth advantage: fifteen connected, tested project modules spanning RAN analytics, forecasting, anomaly detection, RAG, operational guardrails, assurance, APIs, and inventory/site readiness. Its strongest differentiator is the integration path from source reconciliation through assurance and a read-only operations API.

The most relevant external projects show where the next quality step lies. The opportunity is not to increase the project count indiscriminately. It is to move from a broad prototype collection toward a small number of evidence-rich, benchmarked, standards-aligned engineering systems.

This review is based on public repository descriptions and documentation. It is not a code-level security audit, a reproduction of their experiments, or a claim that one project is objectively the best on GitHub.

## Comparable repositories

| Reference | Relevant strengths | Lesson for this portfolio | Boundary |
|---|---|---|---|
| [GoogleCloudPlatform/ran-agent](https://github.com/GoogleCloudPlatform/ran-agent) | Multi-agent RAN analytics workflow; specialized agents for data retrieval, analysis, and ML | Introduce explicit agent/tool contracts and traceable task orchestration where they add operational value, but keep the execution boundary policy-enforced and simulation-first | BigQuery/Gemini-oriented example; do not imply compatibility with our current local CSV/API stack |
| [nihal-tej/Telecom-RAG](https://github.com/nihal-tej/Telecom-RAG) | Hybrid dense/BM25 retrieval, reranking, KPI anomaly detection, LLM-assisted RCA, UI | Upgrade Project 08 from TF-IDF retrieval to evaluated hybrid retrieval, reranking, grounded RCA, and measurable abstention | Model and vector-store dependencies require evaluation, licensing review, and compute planning |
| [obiedeh/ai-ran-kpi-forecasting](https://github.com/obiedeh/ai-ran-kpi-forecasting) | Non-RT RIC/rApp pattern, typed KPM-style input and A1 advisory output contracts, time-aware model comparison, reproducible evidence portal | Add a standards-inspired forecasting/advisory module with explicit contracts, temporal evaluation, reproducible artifacts, and human review | Its documented RIC integration boundary is advisory; do not claim live RIC deployment |
| [ChimanSalavati/kac-telecom-anomaly-detection](https://github.com/ChimanSalavati/kac-telecom-anomaly-detection) | Public benchmark reproduction, multiple baselines, fixed seeds, ablations, data-availability documentation, research artefacts | Establish a public-data benchmark track with fixed splits/seeds, baseline comparisons, confidence intervals or repeated runs, and experiment manifests | Results are dataset-specific; production packet captures described by the project are not redistributed |
| [NA-V10/oss_bss_revenue_leakage_platform](https://github.com/NA-V10/oss_bss_revenue_leakage_platform) | Full-stack revenue assurance concept spanning OSS/BSS reconciliation, persisted evidence, streaming alerts, and dashboard/API layers | Consider a separate revenue-assurance extension only after the network/inventory data contracts are mature | Its published description includes scaffolding and demo infrastructure; feature claims require independent verification |

Additional useful references:
- [UditSharma-AI/Telecom-rca-analytics](https://github.com/UditSharma-AI/Telecom-rca-analytics) — integrated RCA dashboards and agent-routed analysis.
- [dyutirs/telecom-network-intelligence-platform](https://github.com/dyutirs/telecom-network-intelligence-platform) — cell/site intelligence and optimization analytics.
- [bubbleran/auto-ran](https://github.com/bubbleran/auto-ran) — AI-assisted RAN configuration planning, digital-twin validation, and controlled O-RAN workflow concepts.
- [teo-tsou/oai-anomaly-detection](https://github.com/teo-tsou/oai-anomaly-detection) — research-oriented 5G anomaly detection and RAN resource-allocation work using OpenAirInterface/FlexRIC.

## Gap analysis

| Dimension | Current portfolio evidence | Benchmark signal | Priority |
|---|---|---|---|
| RAN forecasting | Project 03 is a baseline time-series forecast | KPM-style contracts, multiple baselines, advisory policy artefacts | **P0** |
| Anomaly detection | Project 06 is a synthetic Isolation Forest prototype | Public datasets, model comparisons, ablations, operational alert budgets | **P0** |
| Telecom RAG/RCA | Project 08 is TF-IDF with citations, access groups, and abstention | Hybrid retrieval, reranking, answer grounding, evaluated RCA | **P1** |
| Agentic operations | Project 09 is a deny-by-default state machine with independent approvals, risk tiers, idempotency, change-window enforcement, hash-chained audit, and a cross-project anomaly-to-runbook evidence workflow | Specialized agents, typed tools, workflow traces, simulation-first control | **P1** |
| Integration and assurance | Projects 11–14 connect data feeds, assurance, API, inventory and site readiness | Strong portfolio-level integration already; improve source contracts and evidence | **P0** |
| Research reproducibility | 62 automated tests and CI/container smoke checks | Public benchmark datasets, fixed seeds, model cards, experiment manifests, result artefacts | **P0** |
| Presentation | Root README and project documentation | Published evidence portal, architecture diagrams, concise demo path, citations | **P1** |
| Standards alignment | Telecom domain model and target architecture | Explicit O-RAN-inspired KPM/A1 contracts and carefully scoped integration adapters | **P0** |

## Recommended engineering changes

### 1. Add Project 15: AI-RAN KPI Forecasting and Advisory rApp Pattern

Build a standalone module with:
- Versioned KPM-style telemetry input schema and strict validation.
- Time-ordered training/validation/test splits and naive baseline comparison.
- At least two forecasting approaches, with metrics computed on a held-out future window.
- An advisory policy-candidate output schema; no live network write path.
- Scenario reports for congestion, capacity pressure, and degraded cells.
- Reproducible CLI, fixed seeds, tests, model card, and generated evidence artefacts.
- Explicit O-RAN alignment notes and a clear statement that no RIC integration is exercised.

### 2. Upgrade Project 06 into a benchmarked anomaly-detection study — public-data milestone delivered

The portfolio now includes leakage-safe chronological splits, normal-only training, validation-only threshold calibration, robust MAD and Isolation Forest comparisons, precision/recall/AUPRC, false-alert burden, event recall, detection delay, model/data cards, and CI-generated benchmark artifacts. A pinned TelecomTS public-data run now evaluates 32,000 windows using 432 numeric/temporal features and source-scenario group holdout. A supervised HistGradientBoosting baseline achieved F1 0.797, recall 0.938, and ROC-AUC 0.976; Robust MAD and Isolation Forest remain weak (F1 0.000 and 0.090). These are testbed source-group results, not site/session or future-time generalization. Next: repeated-seed confidence intervals, feature ablations, a second independently licensed dataset, and expert review. Do not compare synthetic and public-dataset scores as if they were directly equivalent.

### 3. Upgrade Project 08 into an evaluated telecom RCA assistant — secure retrieval milestone delivered

Project 08 now has hybrid BM25 + TF-IDF retrieval, lexical reranking, pre-score access-group isolation, approval/effective-date filters, prompt-injection quarantine, source-hash citations, abstention, a bearer-authenticated FastAPI endpoint, and a curated retrieval evaluation set. It remains extractive and does not invoke an LLM. Next: add an independently evaluated semantic embedding retriever and, only after a threat model and generation evaluation, a grounded LLM answer layer.

### 4. Integrate anomaly, retrieval, and governed operations evidence

Project 09 now accepts evidence references and binds them to the proposal digest. Its CI demonstration consumes a Project 06 throughput-drop event and Project 08 radio-runbook citation, builds a reviewable change proposal, and passes it through independent approval and simulation controls. The action is explicitly human-selected; an anomaly or retrieved passage alone never authorizes a network change.

### 5. Strengthen integration contracts

Add explicit canonical identifiers and vendor alias crosswalks with effective dates, provenance, and approval state. Add goods-receipt/transaction history only when the source data supports it. Preserve unresolved mappings as exceptions; never silently fuzzy-match inventory or financial records.

### 6. Publish evidence, not adjectives

For every model and service, publish:
- Dataset provenance, license, schema, time coverage, and known limitations.
- Reproduction command, environment, configuration, and seed.
- Baseline and model metrics on an appropriate holdout.
- Model card, failure analysis, and operational decision boundary.
- CI badge and a concise demonstration path.

## Acceptance criteria for the next release

- All 15 project suites remain green.
- New modules have deterministic unit/integration tests and documented commands.
- No temporal leakage; baseline metrics are reported beside model metrics.
- Public dataset licenses and provenance are documented before data is committed.
- Advisory outputs are clearly distinguished from executable network actions.
- CI regenerates or verifies evidence artefacts rather than relying on manually edited metric claims.
- Documentation accurately distinguishes synthetic, public, and authorized operational data.

## Conclusion

The best route to a distinctive portfolio is **integrated telecom engineering plus reproducible evidence**. Project 15 should be the next delivery because it adds a standards-aware RAN forecasting/advisory pattern without duplicating the existing generic forecasting baseline. Then deepen Project 06 and Project 08 using public benchmark data and measured evaluation.

A repository cannot be guaranteed a “top-list” position through code changes alone. Discoverability also depends on sustained maintenance, credible public evidence, community adoption, useful releases, clear licensing, and external recognition. This review therefore sets engineering acceptance criteria rather than making ranking claims.
