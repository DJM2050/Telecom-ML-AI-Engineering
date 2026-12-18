import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from telecomts_benchmark import (
    convert_record, load_telecomts_jsonl, stratified_source_group_split, _summarize_kpis,
    run_telecomts_benchmark, run_repeated_benchmarks, sha256_file, validate_hub_revision, validate_download_manifest,
)


def make_record(index, anomaly=False, start=None, end=None):
    start = start or pd.Timestamp("2025-01-01T00:00:00Z") + pd.Timedelta(minutes=index)
    end = end or start + pd.Timedelta(seconds=12)
    rng = np.random.default_rng(index + 7)
    kpis = {
        "RSRP": (rng.normal(-75, .4, 128) + (8 if anomaly else 0)).tolist(),
        "DL_BLER": np.maximum(0, rng.normal(.01, .003, 128) + (.12 if anomaly else 0)).tolist(),
        "UL_MCS": (rng.normal(15, 1, 128) - (5 if anomaly else 0)).tolist(),
        "TX_Bytes": np.maximum(0, rng.normal(1200, 100, 128) * (.15 if anomaly else 1)).tolist(),
    }
    return {
        "start_time": start.isoformat(), "end_time": end.isoformat(),
        "_source_group": f"scenario-{index // 10:02d}",
        "sampling_rate": 10, "KPIs": kpis,
        "anomalies": {"exists": anomaly, "type": "Jamming" if anomaly else None,
                      "anomaly_duration": {"start": 0, "end": 127}},
        "labels": {"anomaly_present": "Yes" if anomaly else "No"},
    }


def make_frame():
    rows = []
    anomaly_groups = {1, 4, 7, 10, 13, 16, 19, 22, 25, 28}
    for i in range(300):
        group = i // 10
        rows.append(convert_record(make_record(i, group in anomaly_groups), i + 1))
    return pd.DataFrame(rows).sample(frac=1, random_state=13).reset_index(drop=True)

def test_native_adapter_extracts_numeric_kpi_statistics_only():
    row = convert_record(make_record(0, True), 1)
    assert row["is_anomaly"] == 1
    assert row["event_type"] == "Jamming"
    assert "RSRP__mean" in row and "DL_BLER__q90" in row
    assert not any("description" in key.lower() or "qna" in key.lower() for key in row)


def test_kpi_trend_uses_least_squares_slope():
    features = _summarize_kpis({'A': list(range(8)), 'B': [2 * x for x in range(8)], 'C': [5] * 8})
    assert features['A__trend'] == pytest.approx(1.0)
    assert features['B__trend'] == pytest.approx(2.0)
    assert features['C__trend'] == pytest.approx(0.0)


def test_adapter_rejects_conflicting_label_fields():
    record = make_record(0, True)
    record["labels"]["anomaly_present"] = "No"
    with pytest.raises(ValueError, match="conflicting"):
        convert_record(record, 1)


def test_adapter_rejects_bad_time_window():
    record = make_record(0)
    record["end_time"] = record["start_time"]
    with pytest.raises(ValueError, match="end_time after"):
        convert_record(record, 1)


def test_adapter_rejects_insufficient_numeric_kpis():
    record = make_record(0)
    record["KPIs"] = {"RSRP": [1, 2], "DL_BLER": [0, 1]}
    with pytest.raises(ValueError, match="three numeric KPI"):
        convert_record(record, 1)


def test_jsonl_loader_sorts_rows_and_retains_same_time_windows(tmp_path):
    path = tmp_path / "sample.jsonl"
    records = [make_record(i) for i in range(100)]
    records.append(make_record(99))
    path.write_text("\n".join(json.dumps(x) for x in records), encoding="utf-8")
    loaded = load_telecomts_jsonl(path)
    assert len(loaded) == 101
    assert loaded.start_time.is_monotonic_increasing
    with pytest.raises(ValueError, match="Invalid JSON"):
        path.write_text('{"broken":\n', encoding="utf-8")
        load_telecomts_jsonl(path)


def test_source_group_split_is_stratified_and_prevents_scenario_leakage():
    train, validation, test, metadata = stratified_source_group_split(make_frame())
    train_groups, validation_groups, test_groups = (set(part.source_group) for part in (train, validation, test))
    assert not (train_groups & validation_groups)
    assert not (train_groups & test_groups)
    assert not (validation_groups & test_groups)
    assert all(part.is_anomaly.nunique() == 2 for part in (train, validation, test))
    assert metadata['group_holdout'] is True
    assert metadata['group_leakage'] is False
    assert metadata['source_group_count'] == 30
    assert train.is_anomaly.sum() == 60
    assert len(train[train.is_anomaly == 0]) == metadata['train_fit_rows']

def test_benchmark_fits_only_normal_training_windows_and_reports_window_metrics():
    summary, predictions = run_telecomts_benchmark(make_frame())
    assert set(summary["models"]) == {"robust_window_mad", "isolation_forest", "hist_gradient_boosting_supervised"}
    assert summary["train_anomalies_excluded_from_unsupervised_fit"] == 60
    assert summary["normal_training_windows"] == 120
    assert summary["supervised_training_windows"] == summary["train_partition_windows"]
    assert summary["supervised_training_anomalies"] == 60
    assert "hist_gradient_boosting_supervised" in summary["models"]
    assert summary["split"]["group_holdout"] is True
    assert summary["features"]["selected_feature_count"] > 0
    assert "false_alerts_per_1000_normal_windows" in summary["models"]["robust_window_mad"]
    assert "robust_window_mad_prediction" in predictions
    assert "hist_gradient_boosting_supervised_prediction" in predictions
    assert "source_group" in predictions
    assert summary["models"]["isolation_forest"]["evaluation_unit"] == "window"


def test_benchmark_rejects_invalid_target_fpr():
    with pytest.raises(ValueError, match="target_fpr"):
        run_telecomts_benchmark(make_frame(), target_fpr=1.0)


def test_source_group_split_rejects_missing_group_identity():
    frame = make_frame().drop(columns=['source_group'])
    with pytest.raises(ValueError, match='requires columns'):
        stratified_source_group_split(frame)

def test_dataset_revision_requires_full_immutable_commit_sha():
    assert validate_hub_revision("A" * 40) == "a" * 40
    for revision in ("main", "1b3a88a", "g" * 40, ""):
        with pytest.raises(ValueError, match="40-character"):
            validate_hub_revision(revision)


def test_input_file_sha256_is_streamed_and_reproducible(tmp_path):
    path = tmp_path / "telecomts.jsonl"
    payload = b"window-one\nwindow-two\n"
    path.write_bytes(payload)
    assert sha256_file(path, chunk_size=5) == hashlib.sha256(payload).hexdigest()



def test_revision_pinned_downloader_combines_sources_and_hashes_them(tmp_path):
    from download_telecomts import combine_jsonl_files
    normal = tmp_path / 'normal' / 'chunked.jsonl'
    anomalous = tmp_path / 'anomalous' / 'chunked.jsonl'
    normal.parent.mkdir(parents=True)
    anomalous.parent.mkdir(parents=True)
    normal.write_text('{"id":1}\n', encoding='utf-8')
    anomalous.write_text('{"id":2}\n', encoding='utf-8')
    output = tmp_path / 'combined.jsonl'
    manifest = combine_jsonl_files([normal, anomalous], output)
    combined = [json.loads(line) for line in output.read_text(encoding='utf-8').splitlines()]
    assert [row['_source_group'] for row in combined] == ['anomalous', 'normal']
    assert manifest['source_file_count'] == 2
    assert manifest['source_group_count'] == 2
    assert manifest['record_count'] == 2
    assert [x['path'] for x in manifest['source_files']] == ['anomalous/chunked.jsonl', 'normal/chunked.jsonl']
    assert manifest['combined_file_sha256'] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert sum(item['bytes'] for item in manifest['source_files']) == len('{"id":1}\n'.encode()) + len('{"id":2}\n'.encode())

def test_revision_pinned_downloader_rejects_empty_snapshot(tmp_path):
    from download_telecomts import combine_jsonl_files

    with pytest.raises(ValueError, match="No chunked.jsonl"):
        combine_jsonl_files([], tmp_path / "empty.jsonl")



def test_download_manifest_binds_revision_and_exact_input_hash(tmp_path):
    import json

    data = tmp_path / "telecomts.jsonl"
    data.write_bytes(b'{"sample":nope}\n')
    manifest = {
        "dataset": "AliMaatouk/TelecomTS",
        "dataset_revision": "a" * 40,
        "combined_file_sha256": hashlib.sha256(data.read_bytes()).hexdigest(),
        "combined_file_bytes": data.stat().st_size,
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert validate_download_manifest(path, data, "a" * 40)["dataset"] == "AliMaatouk/TelecomTS"
    with pytest.raises(ValueError, match="revision does not match"):
        validate_download_manifest(path, data, "b" * 40)
    data.write_bytes(b'{"sample":null}\n')
    with pytest.raises(ValueError, match="SHA-256"):
        validate_download_manifest(path, data, "a" * 40)


def test_repeated_seed_evaluation_reports_per_split_and_aggregate_metrics():
    summary, predictions = run_repeated_benchmarks(make_frame(), target_fpr=.01, seeds=[53, 101])
    repeated = summary["repeated_seed_evaluation"]
    assert repeated["repeat_count"] == 2
    assert repeated["requested_seeds"] == [53, 101]
    assert len(repeated["per_seed"]) == 2
    assert repeated["aggregate"]["hist_gradient_boosting_supervised"]["f1"]["mean"] >= 0
    assert repeated["aggregate"]["hist_gradient_boosting_supervised"]["f1"]["sample_std"] >= 0
    assert "robust_window_mad_prediction" in predictions


def test_repeated_seed_evaluation_rejects_duplicate_or_single_seed():
    with pytest.raises(ValueError, match="two unique seeds"):
        run_repeated_benchmarks(make_frame(), target_fpr=.01, seeds=[53, 53])
