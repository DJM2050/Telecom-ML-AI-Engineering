import pytest

from energy_optimization import make_dataset, evaluate


def test_energy_baseline_runs_and_reports_error():
    frame = make_dataset(300, 4)
    result = evaluate(frame)
    assert result["mae_kwh"] >= 0
    assert result["measured_mean_kwh"] > 0
    assert result["predicted_mean_kwh"] > 0
    assert result["train_rows"] + result["test_rows"] == len(frame)
    assert result["data_classification"] == "synthetic demonstration data"
    assert "random holdout" in result["evaluation_mode"]


def test_generator_rejects_small_dataset():
    with pytest.raises(ValueError, match="at least 40"):
        make_dataset(20)


def test_evaluation_rejects_missing_or_nonfinite_values():
    frame = make_dataset(300, 4)
    with pytest.raises(ValueError, match="Missing required columns"):
        evaluate(frame.drop(columns=["active_carriers"]))
    frame.loc[0, "traffic_load_mbps"] = float("inf")
    with pytest.raises(ValueError, match="finite"):
        evaluate(frame)


def test_evaluation_rejects_invalid_physical_ranges():
    frame = make_dataset(300, 4)
    frame.loc[0, "battery_charge_pct"] = 120
    with pytest.raises(ValueError, match="battery_charge_pct"):
        evaluate(frame)
    frame = make_dataset(300, 4)
    frame.loc[0, "energy_kwh"] = 0
    with pytest.raises(ValueError, match="greater than zero"):
        evaluate(frame)
