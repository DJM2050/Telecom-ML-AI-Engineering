import pytest

from tower_inspection.domain import BoundingBox, Detection
from tower_inspection.triage import recommended_action, review_priority


def detection(name, confidence=0.95):
    return Detection(name, confidence, BoundingBox(1, 1, 10, 10))


def test_high_impact_candidate_is_expedited_independent_of_confidence_band():
    assert review_priority(detection("damaged_member", 0.25)) == "expedited_review"


def test_low_confidence_candidate_is_not_silently_dropped():
    assert review_priority(detection("panel_antenna", 0.10)) == "review_uncertain"


def test_antenna_mount_is_planned_review():
    assert review_priority(detection("antenna_mount")) == "planned_review"


def test_recommended_action_requires_known_priority():
    assert "qualified" in recommended_action("expedited_review")
    with pytest.raises(ValueError):
        recommended_action("safe")
