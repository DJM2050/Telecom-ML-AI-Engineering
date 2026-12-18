# Project 08 — Curated Retrieval Evaluation Results

**Execution:** GitHub Actions run [50252429826](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50252429826)  
**Commit:** `89cae14d394395f73b0a16bb81ca52f76a84a29d`  
**Runtime:** Python 3.11

## Evaluation set

- 10 curated telecom retrieval queries.
- 9 answerable queries across transport, RAN, energy, security, and engineering groups.
- 1 no-answer query testing abstention and access-group isolation.
- 13 sample documents including same-group distractors and a restricted HR record.

## Results

| Metric | Result |
|---|---:|
| Recall@3 | 1.000 |
| Precision@3 | 0.333 |
| Mean reciprocal rank | 1.000 |
| No-answer cases | 1 |
| Abstention accuracy | 1.000 |

For all nine answerable queries, the relevant document ranked first. The lower precision@3 reflects two additional non-relevant passages in the returned top-three list. The no-answer query correctly returned no authorized evidence after stopword filtering was corrected.

## Interpretation and limitations

These results verify the retrieval pipeline against its own small, curated synthetic corpus. They do not establish independent telecom expert relevance, answer correctness, production knowledge-base quality, or generalization to 3GPP/O-RAN standards. The sample set is intentionally small and requires expansion with expert-authored queries, graded relevance judgments, difficult paraphrases, stale/conflicting documents, and adversarial access-control tests.

## Reproduce

```bash
python evaluate_retrieval.py --top-k 3 --output-dir reports/latest
python -m pytest -q
```

The CI artifact contains the per-query retrieved IDs and summary metrics: [Project 08 retrieval evaluation](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50252429826/artifacts/17206866462).
