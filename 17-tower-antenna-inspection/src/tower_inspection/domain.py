from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


ALLOWED_CLASSES = {
    "lattice_tower", "monopole", "panel_antenna", "microwave_dish",
    "antenna_mount", "remote_radio_unit", "feeder_cable", "jumper_cable",
    "connector", "grounding_conductor", "cable_support", "corrosion",
    "missing_fastener", "damaged_member", "cable_damage", "displaced_mount",
    "obstruction", "vegetation_encroachment", "unknown_visible_anomaly",
}


@dataclass(frozen=True)
class BoundingBox:
    x1: float
    y1: float
    x2: float
    y2: float

    def validate(self, width: int, height: int) -> None:
        values = (self.x1, self.y1, self.x2, self.y2)
        if not all(isinstance(v, (int, float)) for v in values):
            raise ValueError("Bounding-box coordinates must be numeric")
        if not (0 <= self.x1 < self.x2 <= width and 0 <= self.y1 < self.y2 <= height):
            raise ValueError("Bounding box must be inside the image and have positive area")


@dataclass(frozen=True)
class Detection:
    class_name: str
    confidence: float
    bbox: BoundingBox

    def validate(self, width: int, height: int) -> None:
        if self.class_name not in ALLOWED_CLASSES:
            raise ValueError(f"Unsupported inspection class: {self.class_name}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Confidence must be between 0 and 1")
        self.bbox.validate(width, height)

    def to_dict(self) -> dict[str, Any]:
        return {"class_name": self.class_name, "confidence": round(self.confidence, 5),
                "bbox": asdict(self.bbox)}
