# Project 08 — Curated Retrieval Evaluation Results

**Execution:** GitHub Actions run [50262050050](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50262050050)  
**Commit:** \`326e116d6a41535444b4438b05bb8e5a91b498b3\`  
**Runtime:** Python 3.11

## Evaluation set

- 28 curated telecom retrieval queries.
- 25 answerable queries across transport, RAN, energy, security, engineering, and HR access groups.
- 3 no-answer queries, including access-controlled and genuinely unsupported topics.
- Multiple relevant passages for one cross-domain RAN query.
- Same-group hard negatives for 24 queries.
- Restricted HR material used to test group isolation.
- Relevance labels are hand-authored sample judgments, not an independent telecom SME panel.

## Results

| Metric | Result |
|---|---:|
| Recall@3 | 1.000 |
| Precision@3 | 0.347 |
| Mean reciprocal rank | 1.000 |
| nDCG@3 | 1.000 |
| Answerable-query hit rate | 1.000 |
| No-answer cases | 3 |
| Abstention accuracy | 1.000 |
| Hard-negative rank-1 rate | 0.000 |
| Unauthorized result count | 0 |

All answerable queries retrieved every labeled relevant passage within the top three; the first relevant result ranked first for each answerable query. For the multi-relevant RAN query, both expected passages were returned in the top two. None of the 24 hard-negative sets displaced a relevant passage at rank one. All three no-answer queries abstained, and no unauthorized document was returned.

Precision@3 uses a fixed denominator of three even when the retriever returns fewer than three documents; the minimum-score threshold resulted in 48 total returned passages across the 25 answerable queries. Do not interpret precision@3 as a calibrated probability.

## Interpretation and limitations

These results verify the retrieval pipeline against its own curated synthetic corpus and labels. They do not establish independent telecom expert relevance, answer correctness, production knowledge-base quality, or generalization to 3GPP/O-RAN standards. The set should next receive blind review by telecom SMEs and be expanded with multilingual queries, realistic vendor terminology, conflicting/stale procedures, and more adversarial access-control tests.

The system remains retrieval-only: it does not invoke an LLM, generate novel operational advice, or execute network actions.

## Reproduce

\`\`\`bash
python evaluate_retrieval.py --top-k 3 --output-dir reports/latest
python -m pytest -q
\`\`\`

The CI artifact contains per-query retrieved IDs, relevance ranks, hard-negative outcomes, abstention decisions, and summary metrics: [Project 08 retrieval evaluation](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50262050050/artifacts/17211186382).
