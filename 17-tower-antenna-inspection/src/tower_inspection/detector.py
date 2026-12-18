from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from .domain import BoundingBox, Detection


class Detector(Protocol):
    def predict(self, image_path: str) -> list[Detection]: ...


class LocalYoloDetector:
    """Optional adapter; loads only an explicitly configured local weights file."""

    def __init__(self, weights_path: str):
        path = Path(weights_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError("Configured local model weights file does not exist")
        self.weights_path = path
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("Install requirements-vision.txt to enable YOLO inference") from exc
        # Only load model weights obtained from a trusted source. Never monkeypatch
        # torch.load or silently download a generic pretrained model.
        self.model = YOLO(str(path))

    def predict(self, image_path: str) -> list[Detection]:
        results = self.model.predict(source=image_path, verbose=False)
        detections: list[Detection] = []
        if not results:
            return detections
        result = results[0]
        names = result.names
        for box in (result.boxes if result.boxes is not None else []):
            class_id = int(box.cls[0].item())
            raw_label = names[class_id] if isinstance(names, (list, tuple)) else names.get(class_id, "unknown_visible_anomaly")
            label = str(raw_label).strip().lower()
            if label not in {
                "lattice_tower", "monopole", "panel_antenna", "microwave_dish",
                "antenna_mount", "remote_radio_unit", "feeder_cable", "jumper_cable",
                "connector", "grounding_conductor", "cable_support", "corrosion",
                "missing_fastener", "damaged_member", "cable_damage", "displaced_mount",
                "obstruction", "vegetation_encroachment", "unknown_visible_anomaly",
            }:
                label = "unknown_visible_anomaly"
            coords = [float(v) for v in box.xyxy[0].tolist()]
            detections.append(Detection(label, float(box.conf[0].item()),
                                        BoundingBox(*coords)))
        return detections


def configured_detector() -> LocalYoloDetector | None:
    weights = os.getenv("TOWER_INSPECTION_MODEL_PATH", "").strip()
    return LocalYoloDetector(weights) if weights else None
