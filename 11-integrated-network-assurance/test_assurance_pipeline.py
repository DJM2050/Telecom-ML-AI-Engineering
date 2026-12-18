import pandas as pd
import pytest

from assurance_pipeline import build_summary, generate_dataset, prioritize_sites


def test_generator_is_reproducible_and_has_expected_shape():
    a = generate_dataset(sites=4, days=3, seed=7)
    b = generate_dataset(sites=4, days=3, seed=7)
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 12


def test_priority_pipeline_returns_one_row_per_site_and_sorted_scores():
    result = prioritize_sites(generate_dataset(sites=12, days=5))
    assert len(result) == 12
    assert result.priority_score.between(0, 100).all()
    assert result.priority_score.is_monotonic_decreasing
    assert result.site_id.is_unique
    assert result.recommended_action.notna().all()


def test_summary_is_explicit_about_synthetic_and_advisory_boundary():
    result = prioritize_sites(generate_dataset(sites=5, days=2))
    summary = build_summary(result)
    assert summary["sites_assessed"] == 5
    assert summary["data_classification"] == "synthetic demonstration data"
    assert "no automated network action" in summary["decision_boundary"]


def test_missing_columns_are_rejected():
    with pytest.raises(ValueError, match="Missing required columns"):
        prioritize_sites(pd.DataFrame({"site_id": ["x"]}))


def test_invalid_percentage_is_rejected():
    frame = generate_dataset(sites=2, days=2)
    frame.loc[0, "availability_pct"] = 120
    with pytest.raises(ValueError, match="availability_pct"):
        prioritize_sites(frame)


def test_empty_dataset_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        prioritize_sites(generate_dataset().iloc[0:0])


def test_pipeline_accepts_complete_canonical_csv(tmp_path):
    frame = generate_dataset(sites=3, days=2)
    path = tmp_path / "canonical.csv"
    frame.to_csv(path, index=False)
    loaded = pd.read_csv(path)
    result = prioritize_sites(loaded)
    assert len(result) == 3
