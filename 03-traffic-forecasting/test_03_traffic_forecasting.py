import pandas as pd
import pytest

from traffic_forecasting import make_series, make_features, evaluate_forecast


def test_forecast_pipeline_uses_chronological_holdout():
    data = make_series(120)
    features = make_features(data)
    assert len(features) == 92
    result = evaluate_forecast(data)
    assert result["mae"] >= 0 and result["rmse"] >= 0
    assert len(result["predictions"]) > 0
    assert result["train_rows"] + result["test_rows"] == len(features)
    assert result["data_classification"] == "synthetic demonstration data"
    assert "one-step-ahead" in result["evaluation_mode"]


def test_short_series_rejected():
    with pytest.raises(ValueError):
        make_series(10)


def test_unsorted_or_duplicate_dates_rejected():
    frame = make_series(80)
    with pytest.raises(ValueError, match="chronological"):
        make_features(frame.iloc[::-1])
    frame.loc[1, "day"] = frame.loc[0, "day"]
    with pytest.raises(ValueError, match="unique"):
        make_features(frame)


def test_invalid_or_negative_traffic_rejected():
    frame = make_series(80)
    frame.loc[0, "traffic_gb"] = -1
    with pytest.raises(ValueError, match="negative"):
        evaluate_forecast(frame)
    frame.loc[0, "traffic_gb"] = float("nan")
    with pytest.raises(ValueError, match="valid and non-null"):
        evaluate_forecast(frame)


def test_missing_schema_rejected():
    with pytest.raises(ValueError, match="Missing required columns"):
        make_features(pd.DataFrame({"day": ["2026-01-01"]}))
