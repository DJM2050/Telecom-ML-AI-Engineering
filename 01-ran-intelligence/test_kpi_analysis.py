import pandas as pd
import pytest

from analyze_kpis import analyze_kpis
from generate_synthetic_data import generate_data


def test_generator_is_reproducible():
    a = generate_data(days=5, cells=3, seed=7)
    b = generate_data(days=5, cells=3, seed=7)
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 15


def test_analysis_returns_ranked_cell_summary():
    result = analyze_kpis(generate_data(days=10, cells=4))
    assert len(result) == 4
    assert result["risk_score"].is_monotonic_decreasing
    assert set(result["priority"]).issubset({"Low", "Medium", "High"})


def test_missing_columns_are_rejected():
    with pytest.raises(ValueError, match="Missing required columns"):
        analyze_kpis(pd.DataFrame({"cell_id": ["A"]}))


def test_out_of_range_kpi_is_rejected():
    data = generate_data(days=3, cells=2)
    data.loc[0, "availability_pct"] = 120
    with pytest.raises(ValueError, match="availability_pct"):
        analyze_kpis(data)
