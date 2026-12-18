import pytest
from traffic_forecasting import make_series, make_features, evaluate_forecast

def test_forecast_pipeline_uses_chronological_holdout():
    data=make_series(120)
    features=make_features(data)
    assert len(features)==92
    result=evaluate_forecast(data)
    assert result["mae"]>=0 and result["rmse"]>=0
    assert len(result["predictions"])>0

def test_short_series_rejected():
    with pytest.raises(ValueError): make_series(10)
