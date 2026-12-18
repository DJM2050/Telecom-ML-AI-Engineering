"""Evidence-bound inspection report assembly."""
from datetime import datetime, timezone
from .checklist import Observation, empty_checklist


def build_report(site_id: str, inspection_id: str, reviewer: str,
                 observations: list[Observation], photo_quality: list[dict]):
    for name, value in (("site_id", site_id), ("inspection_id", inspection_id), ("reviewer", reviewer)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} is required")
    if not isinstance(photo_quality, list):
        raise ValueError("photo_quality must be a list")
    validated = [item.validate().to_dict() for item in observations]
    checklist = empty_checklist()
    for item in validated:
        checklist[item["component_group"]][item["finding"]] = item["severity"]
    return {
        "schema_version": "1.0",
        "inspection_id": inspection_id.strip(),
        "site_id": site_id.strip(),
        "reviewer": reviewer.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "workflow_status": "human_review_required",
        "checklist": checklist,
        "observations": validated,
        "photo_quality": photo_quality,
        "limitations": [
            "Image quality checks assess evidence usability only, not structural or RF condition.",
            "Observations are human-entered and are not AI-confirmed defects.",
            "A photograph cannot establish structural integrity, torque, plumb, azimuth, tilt, VSWR, PIM, grounding continuity, or electrical safety.",
            "High or critical observations require the organization's approved competent-person escalation process."
        ]
    }
