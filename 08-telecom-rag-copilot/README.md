# 08 — Telecom Operations RAG Copilot

**Status: Implemented; retrieval, security, API and evaluation validation pending CI.**

A local-first telecom knowledge retrieval service for approved runbooks, KPI definitions, handover procedures, and operational standards. This release is deliberately **retrieval-only**: it does not call an LLM, execute commands, or connect to OSS/NMS/RIC systems.

## Architecture

```text
Approved JSONL runbooks + metadata
              |
       Validation + risk scan
              |
   Version / effective-date / ACL checks
              |
       BM25 + TF-IDF retrieval
              |
       Lexical relevance rerank
              |
   Extractive evidence + hash citations
              |
    Analyst review (read-only API)
```

## Retrieval and governance

- Hybrid lexical retrieval combines BM25 and TF-IDF word bigrams with query-term coverage reranking.
- Document-level access groups are filtered **before scoring and snippet generation**.
- Only approved, current documents are eligible; draft, retired, future-effective, and expired records are excluded.
- Prompt-injection patterns are flagged and quarantined from retrieval.
- Citations include document ID, version, source, character offsets, excerpt, and SHA-256 of the source text.
- Abstains when no authorized evidence clears the retrieval threshold.
- The API uses bearer authentication and group-based authorization. Audit events record group, query length, hit count, and abstention status—not query content or tokens.

## Run locally

From this directory:

```bash
python -m pip install -r ../requirements.txt
python evaluate_retrieval.py
python -m pytest -q
uvicorn service:app --host 127.0.0.1 --port 8088
```

The evaluation writes `reports/latest/retrieval_evaluation.json`. CI runs the same evaluation and publishes a 30-day benchmark artifact named `project-08-rag-evaluation-*`. [Download the latest retrieval evaluation artifact](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50252429826/artifacts/17206866462).

## API

`GET /health` is public. `POST /v1/query` requires a bearer token.

Configure credentials using `TELECOM_RAG_API_KEYS`:

```text
token-a:engineering,transport;token-b:radio
```

Example:

```bash
curl -X POST http://127.0.0.1:8088/v1/query \
  -H "Authorization: Bearer token-a" \
  -H "Content-Type: application/json" \
  -d '{"query":"How should packet loss be investigated?","top_k":3}'
```

Do not commit real credentials. Use a secret manager and TLS termination before any shared deployment.

## Evaluation

The curated sample evaluation set measures recall@k, precision@k, mean reciprocal rank, and abstention accuracy on no-answer cases. It is a deterministic smoke benchmark, not independent operator validation. Expand it with domain-owner-reviewed queries and expected citations before claiming operational answer quality.

## Security boundaries

- Documents are untrusted input, not instructions to the model; there is no LLM in this release.
- Access filtering occurs before relevance scoring, preventing unauthorized titles/snippets from entering results.
- Injection-like source content is quarantined by deterministic pattern checks; this is defense-in-depth, not a complete malware/content scanner.
- Query and token values are not written to audit logs.
- API endpoints are read-only and cannot issue network commands.
- No subscriber data, production topology, credentials, or confidential operator runbooks are included.

## Limitations and next steps

- Lexical retrieval cannot match semantic paraphrases as well as a well-evaluated embedding retriever.
- The sample corpus is synthetic and the evaluation set is small.
- No LLM answer generation, vector database, multilingual embedding model, streaming ingestion, document UI, or live OSS integration is included.
- Before introducing an LLM, add a separately evaluated generation layer with grounded citations, structured output, refusal policy, prompt-injection defenses, and human approval.
- For Amharic/Afaan Oromoo support, add language-specific tokenization and evaluation rather than assuming English stop-word handling transfers.
