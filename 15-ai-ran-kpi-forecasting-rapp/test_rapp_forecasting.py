import numpy as np
import pandas as pd
import pytest

from rapp_forecasting import (
    build_features,
    create_advisory_candidates,
    evaluate_forecaster,
    make_synthetic_kpm_data,
    run_demo,
    validate_kpm_data,
)


def test_synthetic_generator_is_deterministic_and_valid():
    left = make_synthetic_kpm_data(days=50, sites=2, seed=9)
    right = make_synthetic_kpm_data(days=50, sites=2, seed=9)
    pd.testing.assert_frame_equal(left, right)
    assert len(validate_kpm_data(left)) == 100


def test_schema_validation_rejects_missing_columns():
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_kpm_data(pd.DataFrame({"site_id": ["A"]}))


def test_schema_validation_rejects_duplicate_cell_timestamps():
    frame = make_synthetic_kpm_data(days=40, sites=1)
    frame = pd.concat([frame, frame.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="duplicate"):
        validate_kpm_data(frame)


def test_schema_validation_rejects_out_of_range_prb():
    frame = make_synthetic_kpm_data(days=40, sites=1)
    frame.loc[0, "prb_utilization_pct"] = 101
    with pytest.raises(ValueError, match="within"):
        validate_kpm_data(frame)


def test_feature_engineering_uses_prior_values_only():
    frame = make_synthetic_kpm_data(days=45, sites=1)
    features = build_features(frame)
    first = features.iloc[0]
    original = validate_kpm_data(frame)
    source = original[(original.cell_id == first.cell_id) & (original.timestamp < first.timestamp)]
    assert first.lag_1 == pytest.approx(source.iloc[-1].prb_utilization_pct)
    assert first.rolling_mean_7 == pytest.approx(source.tail(7).prb_utilization_pct.mean())


def test_forecast_reports_model_and_seasonal_baseline_on_future_holdout():
    frame = make_synthetic_kpm_data(days=70, sites=2)
    result = evaluate_forecaster(frame)
    assert result["cutoff"] > validate_kpm_data(frame)["timestamp"].min()
    assert len(result["holdout"]) > 0
    assert np.isfinite([result["ridge_mae"], result["ridge_rmse"], result["naive_mae"], result["naive_rmse"]]).all()
    assert result["ridge_mae"] >= 0 and result["naive_mae"] >= 0


def test_candidates_are_advisory_and_require_human_approval():
    frame = make_synthetic_kpm_data(days=60, sites=2)
    result = evaluate_forecaster(frame)
    candidates = create_advisory_candidates(frame, result["model"], threshold=0)
    assert len(candidates) == 2
    assert all(c["status"] == "advisory" and c["approval_required"] is True for c in candidates)


def test_invalid_threshold_is_rejected():
    frame = make_synthetic_kpm_data(days=60, sites=1)
    model = evaluate_forecaster(frame)["model"]
    with pytest.raises(ValueError, match="threshold"):
        create_advisory_candidates(frame, model, threshold=101)


def test_demo_writes_reproducible_evidence(tmp_path):
    result = run_demo(tmp_path)
    assert result["execution_boundary"] == "advisory_only_no_network_write_path"
    assert (tmp_path / "holdout_predictions.csv").exists()
    assert (tmp_path / "advisory_candidates.json").exists()
    assert (tmp_path / "evaluation_summary.json").exists()
