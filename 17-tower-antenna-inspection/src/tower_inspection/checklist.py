"""Human-observation schema for tower and antenna photo reviews."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

COMPONENTS = {
    "tower_structure": ("visible_corrosion", "member_deformation", "missing_or_loose_fasteners", "cracked_weld_or_joint", "obstruction_or_vegetation"),
    "antenna_and_mount": ("antenna_damage", "mount_or_bracket_condition", "visible_alignment_concern", "missing_hardware", "radome_or_cover_damage"),
    "feeders_and_connectors": ("cable_outer_jacket_damage", "connector_or_weatherproofing_concern", "cable_support_or_routing_concern", "grounding_bond_visible_concern"),
    "site_safety_context": ("fall_protection_visible_concern", "access_or_housekeeping_concern", "lightning_protection_visible_concern"),
}
SEVERITIES = {"low", "medium", "high", "critical", "not_assessed"}


@dataclass(frozen=True)
class Observation:
    component_group: str
    finding: str
    severity: Literal["low", "medium", "high", "critical"]
    evidence_note: str
    reviewer: str
    photo_id: str

    def validate(self):
        if self.component_group not in COMPONENTS:
            raise ValueError("Unknown component group")
        if self.finding not in COMPONENTS[self.component_group]:
            raise ValueError("Finding is not valid for component group")
        if self.severity not in SEVERITIES - {"not_assessed"}:
            raise ValueError("Invalid severity")
        for name, value in (("evidence_note", self.evidence_note), ("reviewer", self.reviewer), ("photo_id", self.photo_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        return self

    def to_dict(self):
        self.validate()
        return asdict(self)


def empty_checklist():
    return {group: {item: "not_assessed" for item in findings} for group, findings in COMPONENTS.items()}
