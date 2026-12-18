import pytest

from maintenance_risk import make_dataset, evaluate


def test_maintenance_model_returns_valid_metrics():
    frame = make_dataset(500, 8)
    result = evaluate(frame)
    assert 0 <= result["roc_auc"] <= 1
    assert 0 <= result["average_precision"] <= 1
    assert len(result["model"].feature_importances_) == 5
    assert result["train_rows"] + result["test_rows"] == len(frame)
    assert result["data_classification"] == "synthetic demonstration data"


def test_generator_rejects_small_dataset():
    with pytest.raises(ValueError, match="at least 40"):
        make_dataset(10)


def test_evaluation_rejects_missing_or_nonfinite_features():
    frame = make_dataset(500, 8)
    with pytest.raises(ValueError, match="Missing required columns"):
        evaluate(frame.drop(columns=["vibration_mm_s"]))
    frame.loc[0, "runtime_hours"] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        evaluate(frame)


def test_evaluation_rejects_negative_usage_and_invalid_target():
    frame = make_dataset(500, 8)
    frame.loc[0, "battery_cycles"] = -1
    with pytest.raises(ValueError, match="cannot be negative"):
        evaluate(frame)
    frame = make_dataset(500, 8)
    frame["failure_in_30d"] = 3
    with pytest.raises(ValueError, match="binary"):
        evaluate(frame)
