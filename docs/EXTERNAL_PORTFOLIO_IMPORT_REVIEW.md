# External Portfolio Review — Mohammad Jasim Uddin

**Review date:** 18 December 2026. This review uses public repository metadata, READMEs, source trees and selected implementation files; it is not a full security audit of every upstream project.

Nine repositories were identified under [mohammad-jasim-uddin](https://github.com/mohammad-jasim-uddin). GitHub metadata reports MIT licensing for the reviewed repositories.

| Upstream repository | Capability | Telecom portfolio mapping | Decision |
|---|---|---|---|
| [medical-image-classification-pytorch](https://github.com/mohammad-jasim-uddin/medical-image-classification-pytorch) | PyTorch CNN, synthetic images, training, inference, FastAPI, Streamlit, Docker and tests | Project 16 — Visual Inspection | **Adapted** to synthetic telecom surface-pattern classes; attribution and MIT notice retained. |
| [telcogpt-5g-network-copilot](https://github.com/mohammad-jasim-uddin/telcogpt-5g-network-copilot) | Hugging Face embeddings, FAISS, LangChain RAG, Streamlit | Project 08 — RAG Copilot | **Compared; concepts mapped.** Project 08 already has stronger ACL isolation, prompt-injection quarantine, source hashes, abstention and RBAC. |
| [netopsai-telecom-rag-assistant](https://github.com/mohammad-jasim-uddin/netopsai-telecom-rag-assistant) | Telecom manuals, FAISS, Streamlit, SQLite query logging | Projects 08 and 12 | **Compared; concepts mapped.** Existing retrieval and privacy controls are retained rather than replaced. |
| [weatherflow-analytics](https://github.com/mohammad-jasim-uddin/weatherflow-analytics) | ETL, SQL/SQLite and dashboards | Projects 12–14 | **Pattern reuse only.** ETL and dashboard practices are relevant; weather data and unrelated application code are not. |
| [banking-customer-support-ai-agent](https://github.com/mohammad-jasim-uddin/banking-customer-support-ai-agent) | Message classification, ticket lifecycle, interaction monitoring | Project 09 | **Pattern reuse only.** Telecom approvals remain governed by risk, rollback, idempotency and audit controls. |
| [newsgenie-ai-assistant](https://github.com/mohammad-jasim-uddin/newsgenie-ai-assistant) | Conversational assistant and live news retrieval | None | **Not imported.** No material telecom requirement identified. |
| [uk-cv-matcher-rag](https://github.com/mohammad-jasim-uddin/uk-cv-matcher-rag) | CV/job-description RAG matching | None | **Not imported.** Recruitment matching is outside scope. |
| [fifa-worldcup-rag-assistant](https://github.com/mohammad-jasim-uddin/fifa-worldcup-rag-assistant) | Sports RAG and tournament analytics | None | **Not imported.** Sports content is unrelated. |
| [FIFA-World-Cup-Intelligence-Assistant](https://github.com/mohammad-jasim-uddin/FIFA-World-Cup-Intelligence-Assistant) | Hybrid RAG and sports analytics | None | **Not imported.** Duplicate sports-domain scope. |

## Code-level observations

### Visual CNN

The upstream project has a compact three-class CNN, deterministic synthetic dataset, training/validation loop, macro precision/recall/F1, state-dict persistence, image inference, FastAPI, Streamlit and three tests. Its reported perfect scores are on synthetic data and are not evidence of real-world visual classification. Project 16 changes the label space to synthetic telecom visual patterns and explicitly excludes site-readiness, defect and maintenance claims.

### Telecom RAG projects

TelcoGPT and NetOpsAI are relevant examples of telecom document ingestion, operator-facing Q&A, FAISS retrieval and Streamlit presentation. The inspected TelcoGPT implementation enables FAISS dangerous deserialization for local index loading and has an endpoint-mode dependency/import path that requires verification. NetOpsAI's README describes SQLite query logging. Those implementations were not copied wholesale: Project 08 filters ACLs before scoring, quarantines injection-like sources, uses evidence hashes, abstains without authorized evidence and avoids raw query logging.

### Cross-domain patterns

Weather ETL and banking ticket workflow patterns are useful design references, not standalone telecom applications. Existing Projects 09 and 12–14 already provide telecom-specific workflow, evidence, reconciliation and API boundaries. Importing unrelated FIFA, recruitment or news applications would dilute the portfolio.

## Integration controls

1. Preserve author attribution and MIT notices for adapted source.
2. Do not copy unrelated datasets, generated binaries, model weights, serialized vector indexes, cached credentials or vendor manuals without separate provenance and redistribution rights.
3. Keep upstream URLs and commit identifiers traceable.
4. Adapt to telecom semantics and existing architecture rather than blindly overlaying files.
5. Test imported/adapted code and distinguish synthetic, public and authorized field data.
6. Keep visual findings advisory and human-reviewed; no autonomous network changes or work-order execution.

## Source revisions reviewed

- Medical image classifier: `bc51c152362238f77608ebb49b8f03fe91c52e15`.
- TelcoGPT: `fc9f33531d36cb011a9d1b93dce3d86d5ce6d1cd`.
- NetOpsAI: `5fda41664645227dc10480d139b5deeaf594bbb6`.

This is an integration decision record, not an endorsement or ranking of the upstream author's portfolio.
