"""Human-reviewed tower/antenna inspection record validation.

The model output is a visual cue only. This module validates a human-authored
inspection record; it does not certify structural condition or safety.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

COMPONENTS = {
    "tower_structure", "panel_antenna", "microwave_dish", "mount_bracket",
    "feeder_cable", "connector", "grounding_bond", "lightning_protection",
}
SEVERITIES = {"informational", "low", "medium", "high", "critical"}
DISPOSITIONS = {"no_issue_observed", "monitor", "maintenance_review", "urgent_escalation", "inconclusive"}
REQUIRED = {"site_id", "asset_id", "captured_at", "component", "reviewer_id", "disposition", "severity"}


def validate_inspection_record(record: dict[str, Any]) -> dict[str, Any]:
    """Return a normalized copy or raise ValueError for incomplete/unsafe records."""
    if not isinstance(record, dict):
        raise ValueError("inspection record must be an object")
    missing = sorted(REQUIRED - record.keys())
    if missing:
        raise ValueError("missing required fields: " + ", ".join(missing))
    normalized = dict(record)
    for key in ("site_id", "asset_id", "reviewer_id"):
        if not isinstance(normalized[key], str) or not normalized[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
        normalized[key] = normalized[key].strip()
    if normalized["component"] not in COMPONENTS:
        raise ValueError("component is not in the approved inspection taxonomy")
    if normalized["severity"] not in SEVERITIES:
        raise ValueError("severity is not recognized")
    if normalized["disposition"] not in DISPOSITIONS:
        raise ValueError("disposition is not recognized")
    try:
        captured = datetime.fromisoformat(str(normalized["captured_at"]).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("captured_at must be an ISO-8601 timestamp") from exc
    if captured.tzinfo is None or captured.utcoffset() is None:
        raise ValueError("captured_at must include a timezone offset")
    normalized["captured_at"] = captured.isoformat()
    if normalized["disposition"] == "urgent_escalation" and normalized["severity"] not in {"high", "critical"}:
        raise ValueError("urgent_escalation requires high or critical severity")
    normalized["human_review_required"] = True
    normalized["automated_work_order"] = False
    return normalized
