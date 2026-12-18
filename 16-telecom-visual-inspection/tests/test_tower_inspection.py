import pytest
torch = pytest.importorskip("torch")

from telecom_vision.tower_data import TOWER_CLASS_NAMES, SyntheticTowerAntennaDataset, create_tower_loaders
from telecom_vision.model import TelecomSurfaceCNN
from telecom_vision.tower_inspection import validate_inspection_record


def test_tower_dataset_has_six_balanced_pattern_classes():
    dataset = SyntheticTowerAntennaDataset(n_samples=60)
    assert len(TOWER_CLASS_NAMES) == 6
    assert {int(dataset[i][1]) for i in range(len(dataset))} == set(range(6))
    assert dataset[0][0].shape == (1, 64, 64)


def test_tower_loaders_and_model_dimensions():
    train, valid = create_tower_loaders(batch_size=8, n_samples=60)
    assert len(train.dataset) == 48
    assert len(valid.dataset) == 12
    assert TelecomSurfaceCNN(num_classes=6)(torch.randn(2, 1, 64, 64)).shape == (2, 6)


def valid_record():
    return {"site_id": "SITE-001", "asset_id": "ANT-001",
            "captured_at": "2026-12-19T09:30:00+03:00", "component": "panel_antenna",
            "reviewer_id": "field-reviewer-01", "disposition": "maintenance_review",
            "severity": "medium", "notes": "Example synthetic record"}


def test_inspection_record_is_normalized_and_human_gated():
    result = validate_inspection_record(valid_record())
    assert result["human_review_required"] is True
    assert result["automated_work_order"] is False


def test_rejects_timezone_naive_timestamp():
    record = valid_record()
    record["captured_at"] = "2026-12-19T09:30:00"
    with pytest.raises(ValueError, match="timezone"):
        validate_inspection_record(record)


def test_rejects_invalid_taxonomy_and_unsafe_escalation():
    record = valid_record()
    record["component"] = "unknown_component"
    with pytest.raises(ValueError, match="taxonomy"):
        validate_inspection_record(record)
    record = valid_record()
    record.update(disposition="urgent_escalation", severity="low")
    with pytest.raises(ValueError, match="requires high or critical"):
        validate_inspection_record(record)
