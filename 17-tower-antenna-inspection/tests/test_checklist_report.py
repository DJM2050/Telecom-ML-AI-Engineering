import pytest
from tower_inspection.checklist import Observation, empty_checklist
from tower_inspection.report import build_report


def observation():
    return Observation("tower_structure", "visible_corrosion", "medium",
                       "Rust-like discoloration visible on north face; verify in field.",
                       "reviewer-01", "photo-001")


def test_observation_validation_and_report():
    item = observation()
    report = build_report("SITE-001", "INSP-001", "reviewer-01", [item], [])
    assert report["workflow_status"] == "human_review_required"
    assert report["observations"][0]["finding"] == "visible_corrosion"
    assert report["checklist"]["tower_structure"]["visible_corrosion"] == "medium"
    assert report["checklist"]["tower_structure"]["member_deformation"] == "not_assessed"


def test_reject_unknown_finding():
    item = Observation("tower_structure", "antenna_alignment", "high", "note", "r", "p")
    with pytest.raises(ValueError):
        item.validate()


def test_required_evidence_fields():
    item = Observation("tower_structure", "visible_corrosion", "high", "", "r", "p")
    with pytest.raises(ValueError):
        item.validate()


def test_report_requires_site_identity():
    with pytest.raises(ValueError):
        build_report("", "INSP-001", "reviewer-01", [], [])


def test_observation_rejects_non_string_reviewer():
    item = Observation("tower_structure", "visible_corrosion", "high", "note", None, "p")
    with pytest.raises(ValueError, match="reviewer"):
        item.validate()
