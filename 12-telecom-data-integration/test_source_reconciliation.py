from pathlib import Path

import pandas as pd
import pytest

from source_reconciliation import load_source, reconcile_sources


def write_csv(tmp_path: Path, name: str, rows: list[dict]) -> Path:
    path = tmp_path / f"{name}.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def feeds(tmp_path):
    return {
        "ran": write_csv(tmp_path, "ran", [
            {"date": "2026-10-01", "site_id": "A", "region": "North",
             "availability_pct": 99, "accessibility_pct": 98,
             "retainability_pct": 99, "prb_utilization_pct": 70},
            {"date": "2026-10-01", "site_id": "B", "region": "South",
             "availability_pct": 97, "accessibility_pct": 96,
             "retainability_pct": 98, "prb_utilization_pct": 80},
        ]),
        "transport": write_csv(tmp_path, "transport", [
            {"date": "2026-10-01", "site_id": "A", "latency_ms": 35, "packet_loss_pct": .2},
            {"date": "2026-10-02", "site_id": "C", "latency_ms": 55, "packet_loss_pct": .5},
        ]),
        "energy": write_csv(tmp_path, "energy", [
            {"date": "2026-10-01", "site_id": "A", "energy_kwh_day": 40},
        ]),
        "operations": write_csv(tmp_path, "operations", [
            {"date": "2026-10-01", "site_id": "A", "open_critical_alarms": 1, "open_tickets": 2},
        ]),
    }


def test_outer_join_preserves_unmatched_site_days_and_reports_coverage(tmp_path):
    merged, report = reconcile_sources(feeds(tmp_path))
    assert len(merged) == 3
    assert set(merged.site_id) == {"A", "B", "C"}
    assert report["rows_reconciled"] == 3
    assert report["site_day_coverage_by_source"]["ran"] == 2
    assert report["site_day_coverage_by_source"]["transport"] == 2
    assert report["partial_source_rows"] == 2


def test_missing_values_are_not_imputed(tmp_path):
    merged, report = reconcile_sources(feeds(tmp_path))
    row_b = merged.loc[merged.site_id == "B"].iloc[0]
    assert pd.isna(row_b.latency_ms)
    assert report["imputation_policy"].startswith("none")


def test_duplicate_site_day_keys_are_rejected(tmp_path):
    path = write_csv(tmp_path, "energy", [
        {"date": "2026-10-01", "site_id": "A", "energy_kwh_day": 10},
        {"date": "2026-10-01", "site_id": "A", "energy_kwh_day": 11},
    ])
    with pytest.raises(ValueError, match="duplicate site/day"):
        load_source(path, "energy")


def test_out_of_range_ran_kpi_is_rejected(tmp_path):
    path = write_csv(tmp_path, "ran", [
        {"date": "2026-10-01", "site_id": "A", "region": "North",
         "availability_pct": 101, "accessibility_pct": 98,
         "retainability_pct": 99, "prb_utilization_pct": 70},
    ])
    with pytest.raises(ValueError, match="availability_pct"):
        load_source(path, "ran")


def test_invalid_transport_values_are_rejected(tmp_path):
    path = write_csv(tmp_path, "transport", [
        {"date": "2026-10-01", "site_id": "A", "latency_ms": -1, "packet_loss_pct": .2},
    ])
    with pytest.raises(ValueError, match="cannot be negative"):
        load_source(path, "transport")


def test_invalid_operations_counts_are_rejected(tmp_path):
    path = write_csv(tmp_path, "operations", [
        {"date": "2026-10-01", "site_id": "A", "open_critical_alarms": 1.5, "open_tickets": 2},
    ])
    with pytest.raises(ValueError, match="non-negative integers"):
        load_source(path, "operations")


def test_missing_required_columns_are_rejected(tmp_path):
    path = write_csv(tmp_path, "energy", [{"date": "2026-10-01", "site_id": "A"}])
    with pytest.raises(ValueError, match="missing columns"):
        load_source(path, "energy")


def test_empty_source_set_is_rejected():
    with pytest.raises(ValueError, match="At least one source"):
        reconcile_sources({})


def test_sample_feeds_flow_into_project_11_assurance(tmp_path):
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    sample = root / "12-telecom-data-integration" / "sample_data"
    paths = {
        "ran": sample / "ran.csv",
        "transport": sample / "transport.csv",
        "energy": sample / "energy.csv",
        "operations": sample / "operations.csv",
    }
    canonical, report = reconcile_sources(paths)
    assert report["complete_source_rows"] == 2
    spec = importlib.util.spec_from_file_location(
        "assurance_pipeline",
        root / "11-integrated-network-assurance" / "assurance_pipeline.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    queue = module.prioritize_sites(canonical)
    assert len(queue) == 2
    assert queue.priority_score.between(0, 100).all()


def test_invalid_or_missing_date_is_rejected(tmp_path):
    path = write_csv(tmp_path, "energy", [
        {"date": "", "site_id": "A", "energy_kwh_day": 12},
    ])
    with pytest.raises(ValueError, match="invalid or missing dates"):
        load_source(path, "energy")


def test_missing_measurements_are_preserved_for_quality_reporting(tmp_path):
    path = write_csv(tmp_path, "energy", [
        {"date": "2026-10-01", "site_id": "A", "energy_kwh_day": float("nan")},
    ])
    frame = load_source(path, "energy")
    assert pd.isna(frame.loc[0, "energy_kwh_day"])
