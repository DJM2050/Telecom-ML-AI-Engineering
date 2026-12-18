"""Policy-governed, simulation-only telecom operations workflow engine.

No vendor client, network socket, OSS/NMS adapter, or live execution path exists.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re

READ_ONLY_ACTIONS = {"get_site_status", "get_active_alarms", "get_capacity_snapshot", "draft_incident_ticket"}
CHANGE_ACTIONS = {"restart_cell": 1, "change_power_profile": 1, "modify_radio_parameters": 2}
PARAMETER_ALLOWLIST = {
    "restart_cell": {"maintenance_reference", "reason"},
    "change_power_profile": {"maintenance_reference", "reason", "profile"},
    "modify_radio_parameters": {"maintenance_reference", "reason", "parameter_set_id"},
}
TARGET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,63}$")
IDEMPOTENCY_RE = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")


def _utc(value: datetime | None = None) -> datetime:
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _parse_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("change-window timestamps must be ISO-8601") from exc
    return _utc(parsed)


def _digest(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class PolicyDecision:
    action: str
    allowed: bool
    requires_approval: bool
    required_approvals: int
    reason: str


class OperationsPolicy:
    """Deny-by-default action matrix with distinct requester/approver controls."""

    def evaluate(self, action: str, role: str) -> PolicyDecision:
        if action in READ_ONLY_ACTIONS:
            allowed = role in {"engineer", "admin"}
            return PolicyDecision(action, allowed, False, 0,
                                  "Read-only simulation permitted" if allowed else "Role is not authorized")
        if action in CHANGE_ACTIONS:
            allowed = role in {"engineer", "admin"}
            return PolicyDecision(action, allowed, True, CHANGE_ACTIONS[action],
                                  "Change proposal allowed; explicit independent approval required"
                                  if allowed else "Role is not authorized to propose changes")
        return PolicyDecision(action, False, False, 0, "Unknown action denied by default")


class MockOperationsAgent:
    """Proposal/approval/simulation state machine with idempotency and hash-chained audit."""

    def __init__(self, policy: OperationsPolicy | None = None,
                 approval_ttl: timedelta = timedelta(minutes=15)):
        if approval_ttl.total_seconds() <= 0:
            raise ValueError("approval_ttl must be positive")
        self.policy = policy or OperationsPolicy()
        self.approval_ttl = approval_ttl
        self.proposals: dict[str, dict] = {}
        self.idempotency: dict[str, tuple[str, str]] = {}
        self.audit: list[dict] = []
        self._last_hash = "0" * 64

    def _record(self, event_type: str, actor: str, proposal_id: str | None,
                details: dict, now: datetime) -> dict:
        body = {
            "sequence": len(self.audit) + 1,
            "timestamp": _utc(now).isoformat(),
            "event_type": event_type,
            "actor": actor,
            "proposal_id": proposal_id,
            "details": details,
            "previous_hash": self._last_hash,
        }
        event_hash = _digest(body)
        event = {**body, "event_hash": event_hash}
        self.audit.append(event)
        self._last_hash = event_hash
        return event

    def read_only(self, action: str, actor: str, role: str,
                  target: str, now: datetime | None = None) -> dict:
        instant = _utc(now)
        decision = self.policy.evaluate(action, role)
        if action not in READ_ONLY_ACTIONS or not decision.allowed:
            self._record("read_only_denied", actor, None,
                         {"action": action, "target": target, "reason": decision.reason}, instant)
            raise PermissionError(decision.reason)
        if not TARGET_RE.fullmatch(target):
            raise ValueError("target identifier is invalid")
        result = {
            "action": action, "target": target, "status": "SIMULATED_READ",
            "real_network_execution": False,
            "message": "Mock response only; no OSS/NMS/network connection exists.",
        }
        self._record("read_only_simulated", actor, None,
                     {"action": action, "target": target, "result_status": result["status"]}, instant)
        return result

    def propose(self, action: str, requester: str, requester_role: str, target: str,
                rationale: str, expected_impact: str, rollback_plan: str,
                change_window_start: str, change_window_end: str,
                idempotency_key: str, evidence_refs: list[str],
                params: dict | None = None, now: datetime | None = None) -> dict:
        instant = _utc(now)
        decision = self.policy.evaluate(action, requester_role)
        if action not in CHANGE_ACTIONS or not decision.allowed:
            self._record("proposal_denied", requester, None,
                         {"action": action, "target": target, "reason": decision.reason}, instant)
            raise PermissionError(decision.reason)
        if not TARGET_RE.fullmatch(target):
            raise ValueError("target identifier is invalid")
        if not IDEMPOTENCY_RE.fullmatch(idempotency_key):
            raise ValueError("idempotency_key must be 8-128 safe characters")
        for label, value in (("requester", requester), ("rationale", rationale),
                             ("expected_impact", expected_impact), ("rollback_plan", rollback_plan)):
            if not value or not value.strip() or len(value) > 500:
                raise ValueError(f"{label} is required and must be at most 500 characters")
        start, end = _parse_timestamp(change_window_start), _parse_timestamp(change_window_end)
        if end <= start:
            raise ValueError("change window end must be after start")
        refs = sorted(set(evidence_refs or []))
        if not refs or len(refs) > 10 or any(not isinstance(x, str) or not x.strip() or len(x) > 128 for x in refs):
            raise ValueError("one to ten valid evidence references are required")
        params = dict(params or {})
        if set(params) - PARAMETER_ALLOWLIST[action]:
            raise ValueError("parameters contain keys outside the action allowlist")
        if any(not isinstance(v, str) or not v.strip() or len(v) > 128 for v in params.values()):
            raise ValueError("parameter values must be non-empty strings of at most 128 characters")
        if action == "change_power_profile" and params.get("profile") not in {"standard", "energy_saving", "emergency"}:
            raise ValueError("profile must be standard, energy_saving, or emergency")
        if action == "modify_radio_parameters" and not params.get("parameter_set_id"):
            raise ValueError("modify_radio_parameters requires an approved parameter_set_id")
        request_body = {
            "action": action, "requester": requester, "target": target, "params": params,
            "rationale": rationale, "expected_impact": expected_impact,
            "rollback_plan": rollback_plan, "change_window_start": start.isoformat(),
            "change_window_end": end.isoformat(), "evidence_refs": refs,
        }
        request_digest = _digest(request_body)
        if idempotency_key in self.idempotency:
            existing_id, existing_digest = self.idempotency[idempotency_key]
            if existing_digest != request_digest:
                raise ValueError("idempotency_key was already used for a different request")
            self._record("idempotent_proposal_replay", requester, existing_id,
                         {"request_digest": request_digest}, instant)
            return self.get_proposal(existing_id)
        proposal_id = f"PROP-{len(self.proposals) + 1:05d}"
        proposal = {
            "proposal_id": proposal_id, **request_body,
            "evidence_digest": _digest(refs), "request_digest": request_digest,
            "created_at": instant.isoformat(),
            "approval_expires_at": (instant + self.approval_ttl).isoformat(),
            "required_approvals": decision.required_approvals,
            "approvals": [], "status": "pending_approval", "simulation_result": None,
        }
        self.proposals[proposal_id] = proposal
        self.idempotency[idempotency_key] = (proposal_id, request_digest)
        self._record("proposal_created", requester, proposal_id,
                     {"action": action, "target": target, "required_approvals": decision.required_approvals,
                      "evidence_digest": proposal["evidence_digest"], "request_digest": request_digest}, instant)
        return self.get_proposal(proposal_id)

    def approve(self, proposal_id: str, approver: str, role: str,
                approved: bool = True, now: datetime | None = None) -> dict:
        instant = _utc(now)
        if proposal_id not in self.proposals:
            raise KeyError("proposal not found")
        proposal = self.proposals[proposal_id]
        if proposal["status"] != "pending_approval":
            raise PermissionError(f"proposal is not pending approval: {proposal['status']}")
        if instant > _parse_timestamp(proposal["approval_expires_at"]):
            proposal["status"] = "expired"
            self._record("proposal_expired", approver, proposal_id, {"status": "expired"}, instant)
            raise PermissionError("approval window has expired")
        if role != "admin":
            raise PermissionError("independent admin approval is required")
        if approver == proposal["requester"]:
            raise PermissionError("requester cannot approve their own change")
        if any(item["approver"] == approver for item in proposal["approvals"]):
            raise PermissionError("approver has already recorded a decision")
        if not approved:
            proposal["status"] = "rejected"
            self._record("proposal_rejected", approver, proposal_id,
                         {"action": proposal["action"], "evidence_digest": proposal["evidence_digest"]}, instant)
            return self.get_proposal(proposal_id)
        approval = {
            "approver": approver, "role": role, "approved_at": instant.isoformat(),
            "proposal_digest": proposal["request_digest"],
        }
        proposal["approvals"].append(approval)
        if len(proposal["approvals"]) >= proposal["required_approvals"]:
            proposal["status"] = "approved"
        self._record("proposal_approved", approver, proposal_id,
                     {"approval_count": len(proposal["approvals"]),
                      "required_approvals": proposal["required_approvals"],
                      "proposal_digest": proposal["request_digest"]}, instant)
        return self.get_proposal(proposal_id)

    def simulate(self, proposal_id: str, actor: str = "simulation-engine",
                 now: datetime | None = None) -> dict:
        instant = _utc(now)
        if proposal_id not in self.proposals:
            raise KeyError("proposal not found")
        proposal = self.proposals[proposal_id]
        if proposal["status"] == "simulated":
            return dict(proposal["simulation_result"])
        if proposal["status"] != "approved":
            raise PermissionError(f"proposal cannot be simulated from state {proposal['status']}")
        if instant > _parse_timestamp(proposal["approval_expires_at"]):
            proposal["status"] = "expired"
            self._record("proposal_expired", actor, proposal_id, {"status": "expired"}, instant)
            raise PermissionError("approval window has expired")
        start, end = _parse_timestamp(proposal["change_window_start"]), _parse_timestamp(proposal["change_window_end"])
        if not start <= instant <= end:
            raise PermissionError("simulation is outside the approved change window")
        result = {
            "proposal_id": proposal_id, "action": proposal["action"], "target": proposal["target"],
            "status": "SIMULATED_CHANGE", "simulation_completed": True,
            "real_network_execution": False, "evidence_digest": proposal["evidence_digest"],
            "message": "Approval and policy checks passed; mock simulation only. No network change was made.",
        }
        proposal["status"] = "simulated"
        proposal["simulation_result"] = result
        self._record("change_simulated", actor, proposal_id,
                     {"action": proposal["action"], "target": proposal["target"],
                      "evidence_digest": proposal["evidence_digest"],
                      "real_network_execution": False}, instant)
        return dict(result)

    def get_proposal(self, proposal_id: str) -> dict:
        if proposal_id not in self.proposals:
            raise KeyError("proposal not found")
        return json.loads(json.dumps(self.proposals[proposal_id]))

    def verify_audit_chain(self) -> bool:
        previous = "0" * 64
        for sequence, event in enumerate(self.audit, 1):
            body = {k: v for k, v in event.items() if k != "event_hash"}
            if body.get("sequence") != sequence or body.get("previous_hash") != previous:
                return False
            expected = _digest(body)
            if event.get("event_hash") != expected:
                return False
            previous = expected
        return True

    def run_demo(self, output_dir: str | Path | None = None) -> dict:
        now = datetime.now(timezone.utc)
        read = self.read_only("get_active_alarms", "noc-engineer", "engineer", "SITE-001", now)
        start, end = now - timedelta(minutes=1), now + timedelta(hours=1)
        proposal = self.propose(
            action="restart_cell", requester="noc-engineer", requester_role="engineer",
            target="CELL-001", rationale="Simulated maintenance workflow demonstration",
            expected_impact="Validate approval and workflow controls before a hypothetical restart",
            rollback_plan="Restore prior cell state using the approved change record",
            change_window_start=start.isoformat(), change_window_end=end.isoformat(),
            idempotency_key="demo-restart-cell-001", evidence_refs=["INC-DEMO-001", "RAG-TR-001"],
            params={"maintenance_reference": "CHG-DEMO-001"}, now=now,
        )
        approved = self.approve(proposal["proposal_id"], "change-manager", "admin", now=now)
        result = self.simulate(proposal["proposal_id"], now=now)
        report = {
            "read_only_result": read, "proposal": approved, "simulation_result": result,
            "audit_chain_valid": self.verify_audit_chain(),
            "real_network_execution": False,
        }
        if output_dir is not None:
            out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
            (out / "workflow_demo.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            (out / "audit_chain.json").write_text(json.dumps(self.audit, indent=2), encoding="utf-8")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="reports/latest")
    args = parser.parse_args()
    report = MockOperationsAgent().run_demo(args.output_dir)
    print(json.dumps({"simulation_result": report["simulation_result"],
                      "audit_chain_valid": report["audit_chain_valid"],
                      "real_network_execution": report["real_network_execution"]}, indent=2))


if __name__ == "__main__":
    main()
