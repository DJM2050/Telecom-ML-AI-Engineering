# 08 — Telecom Operations RAG Copilot

**Status: Planned**

## Objective
Create a grounded assistant that retrieves approved telecom operational knowledge and produces traceable answers for engineering and operations teams.

## Scope
- Ingest curated procedures, runbooks, KPI definitions, and sanitized documentation.
- Chunk, index, retrieve, and rerank relevant passages.
- Answer with source citations and abstain when evidence is insufficient.
- Enforce document-level access controls and log retrieval/answer metadata.
- Test prompt injection, poisoned documents, stale procedures, and unsupported answers.

## Planned deliverables
Sanitized sample knowledge base, ingestion pipeline, retrieval evaluation set, API/UI prototype, and security test suite.

## Validation criteria
Citation correctness, retrieval recall, groundedness, abstention quality, access-control tests, and prompt-injection resilience. The assistant must not issue live network commands.
