from datetime import datetime, timedelta, timezone
import json
import pytest
from operations_guardrails import MockOperationsAgent

NOW = datetime(2026, 12, 18, 8, 0, tzinfo=timezone.utc)
START = (NOW - timedelta(minutes=1)).isoformat()
END = (NOW + timedelta(hours=1)).isoformat()


def proposal(agent, action="restart_cell", key="change-req-0001", requester="engineer-a", **kwargs):
    defaults = dict(
        action=action, requester=requester, requester_role="engineer", target="CELL-001",
        rationale="Validate a proposed operational change under controlled simulation",
        expected_impact="Confirm policy and approval workflow before any real change",
        rollback_plan="Restore the previously approved configuration from the change record",
        change_window_start=START, change_window_end=END, idempotency_key=key,
        evidence_refs=["INC-1001", "RAG-TR-001"], params={"maintenance_reference":"CHG-1001"},
        now=NOW,
    )
    defaults.update(kwargs)
    return agent.propose(**defaults)


def test_read_only_operation_is_simulated_and_audited():
    agent=MockOperationsAgent()
    result=agent.read_only("get_site_status","noc-engineer","engineer","SITE-001",NOW)
    assert result["status"]=="SIMULATED_READ" and result["real_network_execution"] is False
    assert agent.audit[0]["event_type"]=="read_only_simulated"


def test_viewer_cannot_use_read_only_operations():
    with pytest.raises(PermissionError):
        MockOperationsAgent().read_only("get_active_alarms","viewer","viewer","SITE-001",NOW)


def test_unknown_action_is_denied_by_default():
    agent=MockOperationsAgent()
    with pytest.raises(PermissionError):
        proposal(agent,action="run_arbitrary_shell")
    assert agent.audit[-1]["event_type"]=="proposal_denied"


def test_change_proposal_requires_complete_change_record():
    agent=MockOperationsAgent()
    with pytest.raises(ValueError,match="rollback_plan"):
        proposal(agent,rollback_plan="")
    with pytest.raises(ValueError,match="evidence"):
        proposal(agent,evidence_refs=[])


def test_proposal_waits_for_approval_and_cannot_execute_directly():
    agent=MockOperationsAgent(); p=proposal(agent)
    assert p["status"]=="pending_approval"
    with pytest.raises(PermissionError,match="pending_approval"):
        agent.simulate(p["proposal_id"],now=NOW)


def test_requester_cannot_approve_own_change():
    agent=MockOperationsAgent(); p=proposal(agent)
    with pytest.raises(PermissionError,match="own change"):
        agent.approve(p["proposal_id"],"engineer-a","admin",now=NOW)


def test_only_admin_can_approve():
    agent=MockOperationsAgent(); p=proposal(agent)
    with pytest.raises(PermissionError,match="admin approval"):
        agent.approve(p["proposal_id"],"peer-engineer","engineer",now=NOW)


def test_approved_change_is_simulated_but_never_applied_to_network():
    agent=MockOperationsAgent(); p=proposal(agent)
    approved=agent.approve(p["proposal_id"],"change-manager","admin",now=NOW)
    assert approved["status"]=="approved"
    result=agent.simulate(p["proposal_id"],now=NOW)
    assert result["status"]=="SIMULATED_CHANGE"
    assert result["simulation_completed"] is True
    assert result["real_network_execution"] is False


def test_high_risk_radio_parameter_change_requires_two_independent_admins():
    agent=MockOperationsAgent()
    p=proposal(agent,action="modify_radio_parameters",key="change-radio-0001",
               params={"parameter_set_id":"PARAM-SET-17"})
    one=agent.approve(p["proposal_id"],"admin-one","admin",now=NOW)
    assert one["status"]=="pending_approval"
    with pytest.raises(PermissionError):
        agent.simulate(p["proposal_id"],now=NOW)
    two=agent.approve(p["proposal_id"],"admin-two","admin",now=NOW)
    assert two["status"]=="approved"
    assert len(two["approvals"])==2


def test_approval_expiry_blocks_late_approval():
    agent=MockOperationsAgent(); p=proposal(agent)
    late=NOW+timedelta(minutes=16)
    with pytest.raises(PermissionError,match="expired"):
        agent.approve(p["proposal_id"],"change-manager","admin",now=late)
    assert agent.get_proposal(p["proposal_id"])["status"]=="expired"


def test_simulation_must_occur_inside_approved_change_window():
    agent=MockOperationsAgent(approval_ttl=timedelta(hours=2))
    p=proposal(agent,change_window_end=(NOW+timedelta(minutes=5)).isoformat())
    agent.approve(p["proposal_id"],"change-manager","admin",now=NOW)
    with pytest.raises(PermissionError,match="change window"):
        agent.simulate(p["proposal_id"],now=NOW+timedelta(minutes=10))


def test_rejected_change_cannot_be_simulated():
    agent=MockOperationsAgent(); p=proposal(agent)
    rejected=agent.approve(p["proposal_id"],"change-manager","admin",approved=False,now=NOW)
    assert rejected["status"]=="rejected"
    with pytest.raises(PermissionError):
        agent.simulate(p["proposal_id"],now=NOW)


def test_idempotency_prevents_duplicate_proposals_and_conflicting_reuse():
    agent=MockOperationsAgent()
    first=proposal(agent,key="idempotent-0001")
    replay=proposal(agent,key="idempotent-0001")
    assert first["proposal_id"]==replay["proposal_id"]
    with pytest.raises(ValueError,match="different request"):
        proposal(agent,key="idempotent-0001",target="CELL-002")


def test_duplicate_approval_is_rejected():
    agent=MockOperationsAgent()
    p=proposal(agent,action="modify_radio_parameters",key="change-radio-dup",
               params={"parameter_set_id":"PARAM-SET-18"})
    agent.approve(p["proposal_id"],"change-manager","admin",now=NOW)
    with pytest.raises(PermissionError,match="already"):
        agent.approve(p["proposal_id"],"change-manager","admin",now=NOW)


def test_audit_hash_chain_detects_tampering():
    agent=MockOperationsAgent(); p=proposal(agent)
    agent.approve(p["proposal_id"],"change-manager","admin",now=NOW)
    agent.simulate(p["proposal_id"],now=NOW)
    assert agent.verify_audit_chain() is True
    agent.audit[0]["details"]["target"]="TAMPERED"
    assert agent.verify_audit_chain() is False


def test_action_parameter_allowlist_blocks_arbitrary_parameters():
    agent=MockOperationsAgent()
    with pytest.raises(ValueError,match="allowlist"):
        proposal(agent,params={"shell_command":"rm -rf /"})


def test_simulation_is_idempotent():
    agent=MockOperationsAgent(); p=proposal(agent)
    agent.approve(p["proposal_id"],"change-manager","admin",now=NOW)
    first=agent.simulate(p["proposal_id"],now=NOW)
    audit_count=len(agent.audit)
    second=agent.simulate(p["proposal_id"],now=NOW+timedelta(minutes=1))
    assert first==second and len(agent.audit)==audit_count


def test_demo_writes_audit_and_workflow_artifacts(tmp_path):
    report=MockOperationsAgent().run_demo(tmp_path)
    assert report["audit_chain_valid"] is True
    assert report["real_network_execution"] is False
    assert (tmp_path/"workflow_demo.json").exists()
    assert json.loads((tmp_path/"audit_chain.json").read_text())


def test_cross_project_evidence_workflow_links_anomaly_rag_and_approval():
    from end_to_end_workflow import run_integrated_demo
    report=run_integrated_demo()
    assert report["anomaly_evidence"]["event_type"]=="throughput_drop"
    assert report["retrieved_citations"]
    refs=report["proposal"]["evidence_refs"]
    assert any(ref.startswith("ANOMALY:") for ref in refs)
    assert any(ref.startswith("RAG:") for ref in refs)
    assert any(ref.startswith("SITE_READINESS:") for ref in refs)
    site_evidence = report["site_operational_readiness_evidence"]
    assert site_evidence["source_endpoint"] == "/api/v1/sites/operational-readiness"
    assert site_evidence["api_contract"] == "authenticated_viewer"
    assert site_evidence["site"]["integration_status"] == "matched"
    assert len(site_evidence["site_sha256"]) == 64
    assert any(site_evidence["site_sha256"] in ref for ref in refs)
    assert report["readiness_decision_boundary"] == "context_for_human_approver_not_an_automated_gate"
    assert report["change_selection_boundary"]=="human_selected_not_model_recommended"
    assert report["proposal"]["status"]=="approved"
    assert report["simulation"]["real_network_execution"] is False
    assert report["audit_chain_valid"] is True


def test_cross_project_workflow_publishes_traceable_artifacts(tmp_path):
    from end_to_end_workflow import run_integrated_demo
    report=run_integrated_demo(tmp_path)
    saved=json.loads((tmp_path/"integrated_evidence_workflow.json").read_text(encoding="utf-8"))
    audit=json.loads((tmp_path/"integrated_audit_chain.json").read_text(encoding="utf-8"))
    assert saved["proposal"]["evidence_digest"]==report["proposal"]["evidence_digest"]
    assert len(audit)>=3


def test_cross_project_workflow_binds_digital_twin_scenario_evidence():
    from end_to_end_workflow import run_integrated_demo

    report = run_integrated_demo()
    twin = report["digital_twin_scenario_evidence"]
    refs = report["proposal"]["evidence_refs"]
    assert twin["source_project"] == "10-telecom-digital-twin"
    assert twin["classification"] == "synthetic scenario assumptions"
    assert twin["comparison"]["baseline"]["capacity_breach"] is False
    assert twin["comparison"]["alternative"]["capacity_breach"] is True
    assert twin["comparison"]["alternative"]["capacity_shortfall_mbps"] == 200.0
    assert len(twin["scenario_sha256"]) == 64
    assert any(twin["scenario_sha256"] in ref for ref in refs)
    assert report["digital_twin_decision_boundary"] == (
        "scenario_context_only_not_a_live_twin_or_action_recommendation"
    )
    assert report["real_network_execution"] is False
