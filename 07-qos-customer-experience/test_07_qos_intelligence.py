import pytest

from qos_intelligence import make_dataset, evaluate


def test_qos_model_evaluates_aggregated_indicators():
    frame = make_dataset(500, 6)
    result = evaluate(frame)
    assert 0 <= result["roc_auc"] <= 1
    assert 0 <= result["average_precision"] <= 1
    assert result["train_rows"] + result["test_rows"] == len(frame)
    assert result["data_classification"] == "synthetic demonstration data"


def test_generator_rejects_small_dataset():
    with pytest.raises(ValueError, match="at least 40"):
        make_dataset(10)


def test_evaluation_rejects_missing_and_nonfinite_inputs():
    frame = make_dataset(500, 6)
    with pytest.raises(ValueError, match="Missing required columns"):
        evaluate(frame.drop(columns=["jitter_ms"]))
    frame.loc[0, "latency_ms"] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        evaluate(frame)


def test_evaluation_rejects_invalid_qos_ranges_and_labels():
    frame = make_dataset(500, 6)
    frame.loc[0, "packet_loss_pct"] = 101
    with pytest.raises(ValueError, match="between 0 and 100"):
        evaluate(frame)
    frame = make_dataset(500, 6)
    frame["qos_degraded"] = 4
    with pytest.raises(ValueError, match="binary"):
        evaluate(frame)
