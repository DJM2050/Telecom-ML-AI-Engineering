import pandas as pd
import pytest

from fault_prediction import make_dataset, train_and_evaluate


def test_fault_pipeline_is_reproducible_and_trains():
    a, b = make_dataset(300, 5), make_dataset(300, 5)
    assert a.equals(b)
    result = train_and_evaluate(a)
    assert "1" in result["report"]
    assert set(result["feature_importance"]) == set(a.columns[:-1])
    assert result["train_rows"] + result["test_rows"] == len(a)
    assert result["data_classification"] == "synthetic demonstration data"


def test_generator_rejects_too_small_sample():
    with pytest.raises(ValueError, match="at least 40"):
        make_dataset(20)


def test_training_rejects_missing_and_nonfinite_inputs():
    frame = make_dataset(300, 5)
    with pytest.raises(ValueError, match="Missing required columns"):
        train_and_evaluate(frame.drop(columns=["availability_pct"]))
    frame.loc[0, "utilization_pct"] = float("inf")
    with pytest.raises(ValueError, match="finite"):
        train_and_evaluate(frame)


def test_training_rejects_invalid_alarm_relationship_and_target():
    frame = make_dataset(300, 5)
    frame.loc[0, "critical_alarm_count"] = frame.loc[0, "alarm_count_15m"] + 1
    with pytest.raises(ValueError, match="cannot exceed"):
        train_and_evaluate(frame)
    frame = make_dataset(300, 5)
    frame["fault_within_window"] = 2
    with pytest.raises(ValueError, match="binary"):
        train_and_evaluate(frame)
