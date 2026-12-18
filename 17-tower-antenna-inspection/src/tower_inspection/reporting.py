from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any

from .domain import Detection
from .triage import recommended_action, review_priority


def build_inspection_record(
    detections: list[Detection], width: int, height: int, *,
    asset_id: str | None = None, capture_reference: str | None = None,
    model_name: str = "unknown", model_version: str = "unknown",
) -> dict[str, Any]:
    if not asset_id or len(asset_id) > 128:
        raise ValueError("asset_id is required and must be at most 128 characters")
    if capture_reference is not None and len(capture_reference) > 256:
        raise ValueError("capture_reference must be at most 256 characters")
    items = []
    for detection in detections:
        detection.validate(width, height)
        priority = review_priority(detection)
        items.append({**detection.to_dict(), "review_priority": priority,
                      "recommended_action": recommended_action(priority)})
    return {
        "schema_version": "1.0",
        "inspection_id": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "asset_id": asset_id,
        "capture_reference": capture_reference,
        "image": {"width": width, "height": height},
        "model": {"name": model_name, "version": model_version},
        "review_required": True,
        "detections": items,
        "disclaimer": "Visual candidates only; not a structural, electrical, RF, or safety certification.",
    }


def to_json(record: dict[str, Any]) -> str:
    return json.dumps(record, indent=2, sort_keys=True)


def _safe_spreadsheet_text(value: Any) -> Any:
    """Neutralize spreadsheet formula prefixes in user-controlled CSV text."""
    if not isinstance(value, str):
        return value
    candidate = value.lstrip(" \\t\\r\\n")
    if candidate.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def to_csv(record: dict[str, Any]) -> str:
    buffer = io.StringIO()
    fields = ["asset_id", "capture_reference", "class_name", "confidence",
              "x1", "y1", "x2", "y2", "review_priority", "recommended_action"]
    writer = csv.DictWriter(buffer, fieldnames=fields)
    writer.writeheader()
    for item in record["detections"]:
        row = {"asset_id": record["asset_id"], "capture_reference": record["capture_reference"],
               "class_name": item["class_name"], "confidence": item["confidence"],
               **item["bbox"], "review_priority": item["review_priority"],
               "recommended_action": item["recommended_action"]}
        writer.writerow({key: _safe_spreadsheet_text(value) for key, value in row.items()})
    return buffer.getvalue()
