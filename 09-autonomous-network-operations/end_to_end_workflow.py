"""Cross-project simulation: Project 06 anomaly -> Project 08 runbook -> Project 09 approval.

The change action is explicitly human-selected, not inferred by either model.
No live network executor exists.
"""
from __future__ import annotations
import argparse, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "06-network-anomaly-detection"))
sys.path.insert(0, str(ROOT / "08-telecom-rag-copilot"))

from anomaly_detection import make_synthetic_telemetry, run_benchmark
from rag_copilot import TelecomKnowledgeBase, load_documents
from operations_guardrails import MockOperationsAgent


def run_integrated_demo(output_dir=None):
    telemetry = make_synthetic_telemetry()
    anomaly_summary, predictions = run_benchmark(telemetry)
    candidates = predictions[
        (predictions["event_type"] == "throughput_drop")
        & (predictions["is_anomaly"] == 1)
        & (predictions["robust_mad_prediction"] == 1)
    ]
    if candidates.empty:
        raise RuntimeError("Synthetic throughput-drop event was not detected")
    event = candidates.iloc[0]
    anomaly = {
        "event_id": str(event["event_id"]), "event_type": str(event["event_type"]),
        "timestamp": event["timestamp"].isoformat(),
        "robust_mad_score": float(event["robust_mad_score"]),
        "prediction": int(event["robust_mad_prediction"]), "label": int(event["is_anomaly"]),
    }
    docs = load_documents(ROOT / "08-telecom-rag-copilot" / "knowledge_base" / "sample_runbooks.jsonl")
    kb = TelecomKnowledgeBase(docs)
    query = "What should I review when a radio cell has throughput degradation and high PRB utilization?"
    citations = kb.retrieve(query, {"radio"}, top_k=3)
    if not citations:
        raise RuntimeError("No approved radio runbook evidence retrieved")
    now = datetime.now(timezone.utc)
    agent = MockOperationsAgent()
    proposal = agent.propose(
        action="restart_cell", requester="synthetic-noc-engineer", requester_role="engineer",
        target="SYNTH-CELL-001",
        rationale="Human-selected demonstration proposal to verify governance; not a model-generated remediation.",
        expected_impact="Demonstrate evidence traceability and approval controls only; no service impact is asserted.",
        rollback_plan="No rollback is executed in this simulation; a real change requires an approved restoration plan.",
        change_window_start=(now-timedelta(minutes=1)).isoformat(),
        change_window_end=(now+timedelta(hours=1)).isoformat(),
        idempotency_key="e2e-change-demo-0001",
        evidence_refs=[f"ANOMALY:{anomaly['event_id']}", f"RAG:{citations[0]['doc_id']}"],
        params={"maintenance_reference":"CHG-SYNTH-001"}, now=now,
    )
    approved = agent.approve(proposal["proposal_id"], "synthetic-change-manager", "admin", now=now)
    simulation = agent.simulate(proposal["proposal_id"], now=now)
    report = {
        "workflow": "project06_anomaly_to_project08_runbook_to_project09_governed_simulation",
        "anomaly_evidence": anomaly, "anomaly_methodology": anomaly_summary["methodology"],
        "rag_query": query, "retrieved_citations": citations,
        "change_selection_boundary": "human_selected_not_model_recommended",
        "proposal": approved, "simulation": simulation,
        "audit_chain_valid": agent.verify_audit_chain(), "real_network_execution": False,
    }
    if output_dir is not None:
        out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
        (out/"integrated_evidence_workflow.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        (out/"integrated_audit_chain.json").write_text(json.dumps(agent.audit,indent=2),encoding="utf-8")
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",default="reports/integrated")
    args=parser.parse_args()
    report=run_integrated_demo(args.output_dir)
    print(json.dumps({
        "anomaly_event":report["anomaly_evidence"]["event_id"],
        "primary_citation":report["retrieved_citations"][0]["doc_id"],
        "proposal_status":report["proposal"]["status"],
        "simulation_status":report["simulation"]["status"],
        "audit_chain_valid":report["audit_chain_valid"],
        "real_network_execution":report["real_network_execution"],
    },indent=2))


if __name__=="__main__": main()
