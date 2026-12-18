import numpy as np
import pandas as pd
import pytest
from anomaly_detection import FEATURES, RobustKPIModel, chronological_split, load_labeled_csv, make_synthetic_telemetry, run_benchmark, validate_telemetry


def test_generator_is_deterministic_and_training_period_clean():
    a=make_synthetic_telemetry(1200,7); b=make_synthetic_telemetry(1200,7)
    pd.testing.assert_frame_equal(a,b); assert a.iloc[:720].is_anomaly.sum()==0; assert a.is_anomaly.sum()>0


def test_validation_rejects_missing_columns():
    with pytest.raises(ValueError,match="Missing required"): validate_telemetry(pd.DataFrame({"timestamp":["2026-01-01"]}))


def test_validation_rejects_duplicate_timestamps():
    f=make_synthetic_telemetry(500); f.loc[1,"timestamp"]=f.loc[0,"timestamp"]
    with pytest.raises(ValueError,match="unique"): validate_telemetry(f)


def test_validation_rejects_invalid_labels_and_nonfinite_features():
    f=make_synthetic_telemetry(500); f.loc[0,"is_anomaly"]=2
    with pytest.raises(ValueError,match="binary"): validate_telemetry(f)
    f=make_synthetic_telemetry(500); f.loc[0,FEATURES[0]]=np.inf
    with pytest.raises(ValueError,match="finite"): validate_telemetry(f)


def test_chronological_split_has_no_overlap_and_normal_train():
    train,val,test=chronological_split(make_synthetic_telemetry(1200))
    assert train.timestamp.max()<val.timestamp.min()<test.timestamp.min()
    assert train.is_anomaly.sum()==0 and val.is_anomaly.sum()>0 and test.is_anomaly.sum()>0


def test_robust_model_scores_are_finite():
    train,_,_=chronological_split(make_synthetic_telemetry(1200))
    scores=RobustKPIModel().fit(train).score_samples(train)
    assert len(scores)==len(train) and np.isfinite(scores).all()


def test_benchmark_compares_detectors_and_reports_alert_metrics():
    summary,pred=run_benchmark(make_synthetic_telemetry(1200))
    assert set(summary["models"])=={"robust_mad","isolation_forest"}
    for m in summary["models"].values():
        assert 0<=m["precision"]<=1 and 0<=m["recall"]<=1 and 0<=m["event_recall"]<=1
        assert m["event_count"]>0 and m["false_alerts_per_1000_normal_samples"]>=0
    assert "isolation_forest_prediction" in pred


def test_invalid_target_fpr_is_rejected():
    with pytest.raises(ValueError,match="target_fpr"): run_benchmark(make_synthetic_telemetry(1200),.8)


def test_csv_adapter_supports_timestamp_and_label_aliases(tmp_path):
    f=make_synthetic_telemetry(500).rename(columns={"timestamp":"time","is_anomaly":"label"})
    path=tmp_path/"kpis.csv"; f.to_csv(path,index=False)
    loaded=load_labeled_csv(path,"time","label")
    assert len(loaded)==len(f) and loaded.is_anomaly.sum()==f.label.sum()


def test_training_anomalies_are_rejected():
    f=make_synthetic_telemetry(1200); f.loc[5,"is_anomaly"]=1
    with pytest.raises(ValueError,match="normal samples only"): run_benchmark(f)


def test_cli_runs_end_to_end_and_writes_benchmark_artifacts(tmp_path):
    import json
    import subprocess
    import sys
    result = subprocess.run(
        [sys.executable, "anomaly_detection.py", "--output-dir", str(tmp_path)],
        check=True, capture_output=True, text=True,
    )
    summary = json.loads((tmp_path / "benchmark_summary.json").read_text(encoding="utf-8"))
    assert summary["methodology"]["test_usage"] == "final evaluation only"
    assert (tmp_path / "test_predictions.csv").exists()
    assert (tmp_path / "synthetic_telemetry.csv").exists()
    assert '"models"' in result.stdout
