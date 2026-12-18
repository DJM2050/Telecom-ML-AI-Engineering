"""Evidence-bound inspection report assembly."""
from datetime import datetime, timezone
from .checklist import Observation, empty_checklist

def build_report(site_id: str, inspection_id: str, reviewer: str, observations: list[Observation], photo_quality: list[dict]):
    if not all(x.strip() for x in (site_id, inspection_id, reviewer)):
        raise ValueError("site_id, inspection_id, and reviewer are required")
    validated = [item.validate().to_dict() for item in observations]
    return {
        "schema_version": "1.0",
        "inspection_id": inspection_id,
        "site_id": site_id,
        "reviewer": reviewer,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "workflow_status": "human_review_required",
        "checklist": empty_checklist(),
        "observations": validated,
        "photo_quality": photo_quality,
        "limitations": [
            "Image quality checks assess evidence usability only, not structural or RF condition.",
            "Observations are human-entered and are not AI-confirmed defects.",
            "A photograph cannot establish structural integrity, torque, plumb, azimuth, tilt, VSWR, PIM, grounding continuity, or electrical safety.",
            "High or critical observations require the organization's approved competent-person escalation process."
        ]
    }
