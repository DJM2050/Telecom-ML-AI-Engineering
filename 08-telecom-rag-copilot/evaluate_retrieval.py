"""Deterministic, ACL-aware retrieval evaluation for the sample telecom knowledge base."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from rag_copilot import TelecomKnowledgeBase, load_documents


def load_cases(path: Path) -> list[dict]:
    cases = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                cases.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid evaluation JSON on line {line_number}") from exc
    return cases


def evaluate_retrieval(kb: TelecomKnowledgeBase, cases: list[dict], k: int = 3) -> dict:
    if not cases:
        raise ValueError("At least one evaluation case is required")
    if not 1 <= k <= 20:
        raise ValueError("k must be between 1 and 20")

    documents = {doc.doc_id: doc for doc in kb.documents}
    seen_query_ids = set()
    rows = []
    reciprocal_ranks, recalls, precisions, ndcgs, abstention_hits = [], [], [], [], []
    answerable_hit_count = 0
    hard_negative_query_count = 0
    hard_negative_rank1_count = 0
    unauthorized_result_count = 0
    total_results = 0

    for index, case in enumerate(cases, start=1):
        query_id = str(case.get("query_id", "")).strip()
        query = case.get("query")
        groups_value = case.get("user_groups")
        if not query_id or query_id in seen_query_ids:
            raise ValueError(f"Evaluation query_id is missing or duplicated at case {index}")
        seen_query_ids.add(query_id)
        if not isinstance(query, str) or not query.strip():
            raise ValueError(f"Evaluation query {query_id} has no query text")
        if not isinstance(groups_value, list) or not groups_value or not all(isinstance(x, str) for x in groups_value):
            raise ValueError(f"Evaluation query {query_id} must define non-empty user_groups")
        groups = set(groups_value)
        relevant = set(case.get("relevant_doc_ids", []))
        hard_negatives = set(case.get("hard_negative_doc_ids", []))
        if relevant & hard_negatives:
            raise ValueError(f"Query {query_id} labels a document as both relevant and hard-negative")
        expected = relevant | hard_negatives
        unknown = expected - documents.keys()
        if unknown:
            raise ValueError(f"Query {query_id} references unknown document IDs: {sorted(unknown)}")
        inaccessible = [
            doc_id for doc_id in relevant
            if documents[doc_id].access_group not in groups or documents[doc_id].status != "approved"
        ]
        if inaccessible:
            raise ValueError(f"Query {query_id} has relevant documents not accessible to its user_groups: {sorted(inaccessible)}")
        inaccessible_negatives = [
            doc_id for doc_id in hard_negatives
            if documents[doc_id].access_group not in groups or documents[doc_id].status != "approved"
        ]
        if inaccessible_negatives:
            raise ValueError(f"Query {query_id} has hard negatives not accessible to its user_groups: {sorted(inaccessible_negatives)}")

        hits = kb.retrieve(query, groups, top_k=k)
        ids = [hit["doc_id"] for hit in hits]
        found = relevant.intersection(ids)
        total_results += len(ids)
        unauthorized = [
            doc_id for doc_id in ids
            if documents[doc_id].access_group not in groups or documents[doc_id].status != "approved"
        ]
        unauthorized_result_count += len(unauthorized)

        relevant_ranks = sorted(ids.index(doc_id) + 1 for doc_id in found)
        hard_negative_rank1 = bool(ids and ids[0] in hard_negatives)
        if hard_negatives:
            hard_negative_query_count += 1
            hard_negative_rank1_count += int(hard_negative_rank1)

        if relevant:
            answerable_hit_count += int(bool(found))
            recalls.append(len(found) / len(relevant))
            precisions.append(len(found) / k)
            reciprocal_ranks.append(1 / relevant_ranks[0] if relevant_ranks else 0.0)
            dcg = sum(1 / math.log2(rank + 1) for rank in relevant_ranks)
            ideal_count = min(len(relevant), k)
            idcg = sum(1 / math.log2(rank + 1) for rank in range(1, ideal_count + 1))
            ndcgs.append(dcg / idcg if idcg else 0.0)
        else:
            abstention_hits.append(1.0 if not hits else 0.0)

        rows.append({
            "query_id": query_id,
            "retrieved_doc_ids": ids,
            "relevant_doc_ids": sorted(relevant),
            "relevant_retrieved": sorted(found),
            "relevant_ranks": relevant_ranks,
            "hard_negative_doc_ids": sorted(hard_negatives),
            "hard_negative_rank1": hard_negative_rank1,
            "unauthorized_doc_ids": unauthorized,
            "abstained": not bool(hits),
        })

    answerable_count = len(recalls)
    no_answer_count = len(abstention_hits)
    return {
        "query_count": len(cases),
        "answerable_query_count": answerable_count,
        "answerable_hit_rate": answerable_hit_count / answerable_count if answerable_count else None,
        "recall_at_k": sum(recalls) / answerable_count if answerable_count else 0.0,
        "precision_at_k": sum(precisions) / answerable_count if answerable_count else 0.0,
        "mean_reciprocal_rank": sum(reciprocal_ranks) / answerable_count if answerable_count else 0.0,
        "ndcg_at_k": sum(ndcgs) / answerable_count if answerable_count else 0.0,
        "no_answer_case_count": no_answer_count,
        "abstention_accuracy": sum(abstention_hits) / no_answer_count if no_answer_count else None,
        "hard_negative_query_count": hard_negative_query_count,
        "hard_negative_rank1_count": hard_negative_rank1_count,
        "hard_negative_rank1_rate": hard_negative_rank1_count / hard_negative_query_count if hard_negative_query_count else None,
        "unauthorized_result_count": unauthorized_result_count,
        "unauthorized_result_rate": unauthorized_result_count / total_results if total_results else 0.0,
        "total_retrieved_results": total_results,
        "k": k,
        "cases": rows,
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
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "retrieval_evaluation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "cases"}, indent=2))


if __name__ == "__main__":
    main()
