from __future__ import annotations

from .domain import Detection


HIGH_REVIEW_CLASSES = {
    "damaged_member", "missing_fastener", "cable_damage", "displaced_mount",
    "corrosion", "grounding_conductor", "unknown_visible_anomaly",
}
MEDIUM_REVIEW_CLASSES = {
    "feeder_cable", "jumper_cable", "connector", "antenna_mount",
    "obstruction", "vegetation_encroachment",
}


def review_priority(detection: Detection, min_confidence: float = 0.20) -> str:
    """Return a human-review queue, never an asset safety/condition verdict."""
    if not 0.0 <= min_confidence <= 1.0:
        raise ValueError("min_confidence must be between 0 and 1")
    if detection.confidence < min_confidence:
        return "review_uncertain"
    if detection.class_name in HIGH_REVIEW_CLASSES:
        return "expedited_review"
    if detection.class_name in MEDIUM_REVIEW_CLASSES:
        return "planned_review"
    return "routine_review"


def recommended_action(priority: str) -> str:
    actions = {
        "expedited_review": "Arrange prompt assessment by a qualified telecom/site engineer.",
        "planned_review": "Include in the next planned inspection by a competent technician.",
        "routine_review": "Record and verify during the normal inspection cycle.",
        "review_uncertain": "Manually verify the image region; do not discard the candidate.",
    }
    if priority not in actions:
        raise ValueError("Unknown review priority")
    return actions[priority]
