# Model Card — Telecom Operations RAG Copilot

## System type
Hybrid lexical information retrieval with extractive evidence display. It is not a generative language model.

## Intended use
Search approved telecom runbooks and operational reference material for engineering and NOC analysts. Provide traceable source excerpts for human review.

## Out-of-scope use
Autonomous remediation, network configuration, subscriber-level decisions, security incident attribution, and unsupervised operational recommendations.

## Retrieval components
- BM25 term-frequency retrieval.
- TF-IDF word unigram/bigram similarity.
- Query-term coverage reranking.
- Minimum-score abstention threshold.
- Document ACL, approval-state, and effective-date filters.

## Evidence and citations
Each result includes source ID, version, excerpt, character offsets, relevance components, and SHA-256 of source text. The response is extractive; no generated facts are added.

## Evaluation
Curated sample queries measure recall@k, precision@k, MRR, and no-answer abstention accuracy. CI runs unit/security/API tests and the sample retrieval evaluation.

## Limitations
- Lexical retrieval has limited semantic paraphrase handling.
- Sample documents and query labels are synthetic.
- No independent operator evaluation or multilingual validation has been performed.
- Injection scanning uses deterministic patterns and is not comprehensive.
- Ranking scores are not calibrated probabilities.

## Human oversight
Verify source ownership, version, effective date, and applicability before operational use. The system does not perform network actions.
