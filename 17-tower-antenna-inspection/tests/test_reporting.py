import csv
import io

import pytest

from tower_inspection.domain import BoundingBox, Detection
from tower_inspection.reporting import build_inspection_record, to_csv, to_json


def test_report_contains_provenance_and_review_boundary():
    record = build_inspection_record(
        [Detection("panel_antenna", 0.88, BoundingBox(2, 3, 20, 30))],
        100, 100, asset_id="SITE-001", capture_reference="image-001",
        model_name="tower-detector", model_version="test",
    )
    assert record["review_required"] is True
    assert "not a structural" in record["disclaimer"]
    assert record["detections"][0]["review_priority"] == "routine_review"
    assert '"asset_id": "SITE-001"' in to_json(record)


def test_csv_has_one_row_per_detection():
    record = build_inspection_record([
        Detection("corrosion", 0.8, BoundingBox(1, 1, 10, 10)),
        Detection("panel_antenna", 0.9, BoundingBox(2, 2, 12, 12)),
    ], 100, 100, asset_id="SITE-002")
    rows = list(csv.DictReader(io.StringIO(to_csv(record))))
    assert len(rows) == 2
    assert rows[0]["review_priority"] == "expedited_review"


def test_asset_id_is_mandatory():
    with pytest.raises(ValueError):
        build_inspection_record([], 100, 100, asset_id="")


def test_csv_neutralizes_formula_injection_in_user_metadata():
    record = build_inspection_record([Detection("panel_antenna", 0.9, BoundingBox(1, 1, 10, 10))], 100, 100, asset_id="=HYPERLINK(\"https://example.invalid\")", capture_reference="@SUM(1,1)")
    rows = list(csv.DictReader(io.StringIO(to_csv(record))))
    assert len(rows) == 1
    assert rows[0]["asset_id"].startswith("'=HYPERLINK")
    assert rows[0]["capture_reference"].startswith("'@SUM")
