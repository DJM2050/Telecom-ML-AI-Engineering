"""Deterministic retrieval evaluation for the sample telecom knowledge base."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from rag_copilot import TelecomKnowledgeBase, load_documents


def load_cases(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def evaluate_retrieval(kb: TelecomKnowledgeBase, cases: list[dict], k: int = 3) -> dict:
    if not cases:
        raise ValueError("At least one evaluation case is required")
    rows = []
    reciprocal_ranks, recalls, precisions, abstention_hits = [], [], [], []
    answerable = 0
    for case in cases:
        relevant = set(case.get("relevant_doc_ids", []))
        hits = kb.retrieve(case["query"], set(case["user_groups"]), top_k=k)
        ids = [h["doc_id"] for h in hits]
        found = relevant.intersection(ids)
        if relevant:
            answerable += 1
            recalls.append(len(found) / len(relevant))
            precisions.append(len(found) / k)
            ranks = [ids.index(doc_id) + 1 for doc_id in found]
            reciprocal_ranks.append(1 / min(ranks) if ranks else 0.0)
        else:
            abstention_hits.append(1.0 if not hits else 0.0)
        rows.append({
            "query_id": case["query_id"], "retrieved_doc_ids": ids,
            "relevant_doc_ids": sorted(relevant), "relevant_retrieved": sorted(found),
            "abstained": not bool(hits),
        })
    return {
        "query_count": len(cases), "answerable_query_count": answerable,
        "recall_at_k": sum(recalls) / len(recalls) if recalls else 0.0,
        "precision_at_k": sum(precisions) / len(precisions) if precisions else 0.0,
        "mean_reciprocal_rank": sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0,
        "no_answer_case_count": len(abstention_hits),
        "abstention_accuracy": sum(abstention_hits) / len(abstention_hits) if abstention_hits else None,
        "k": k, "cases": rows,
        "evaluation_boundary": "curated_sample_queries_not_independent_operator_validation",
    }


def main():
    base = Path(__file__).parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--documents", default=str(base / "knowledge_base/sample_runbooks.jsonl"))
    parser.add_argument("--queries", default=str(base / "evaluation/queries.jsonl"))
    parser.add_argument("--output-dir", default=str(base / "reports/latest"))
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    kb = TelecomKnowledgeBase(load_documents(args.documents))
    result = evaluate_retrieval(kb, load_cases(Path(args.queries)), args.top_k)
    out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "retrieval_evaluation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "cases"}, indent=2))


if __name__ == "__main__":
    main()
