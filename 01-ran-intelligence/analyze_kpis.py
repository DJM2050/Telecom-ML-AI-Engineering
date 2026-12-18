"""Validate RAN KPI data and produce a transparent cell-priority report."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {
    "date", "cell_id", "region", "availability_pct", "accessibility_pct",
    "retainability_pct", "dl_prb_utilization_pct", "avg_dl_throughput_mbps",
}


def analyze_kpis(frame: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Input dataset is empty")

    data = frame.copy()
    numeric = sorted(REQUIRED_COLUMNS.intersection(data.select_dtypes(include="number").columns))
    for column in numeric:
        if data[column].isna().any():
            raise ValueError(f"Null values found in {column}")
    for column in ["availability_pct", "accessibility_pct", "retainability_pct", "dl_prb_utilization_pct"]:
        if not data[column].between(0, 100).all():
            raise ValueError(f"{column} must be between 0 and 100")
    if (data["avg_dl_throughput_mbps"] < 0).any():
        raise ValueError("avg_dl_throughput_mbps cannot be negative")

    grouped = data.groupby(["cell_id", "region"], as_index=False).agg(
        observations=("date", "count"),
        availability_pct=("availability_pct", "mean"),
        accessibility_pct=("accessibility_pct", "mean"),
        retainability_pct=("retainability_pct", "mean"),
        dl_prb_utilization_pct=("dl_prb_utilization_pct", "mean"),
        avg_dl_throughput_mbps=("avg_dl_throughput_mbps", "mean"),
    )
    # Transparent rule-based screening score, not a trained ML model.
    grouped["risk_score"] = (
        (100 - grouped["availability_pct"]) * 0.30
        + (100 - grouped["accessibility_pct"]) * 0.20
        + (100 - grouped["retainability_pct"]) * 0.20
        + grouped["dl_prb_utilization_pct"].clip(lower=0) * 0.20
        + (100 - grouped["avg_dl_throughput_mbps"].clip(upper=100)) * 0.10
    ).round(3)
    grouped["priority"] = pd.cut(
        grouped["risk_score"],
        bins=[-float("inf"), 8, 15, float("inf")],
        labels=["Low", "Medium", "High"],
    ).astype(str)
    return grouped.sort_values(["risk_score", "cell_id"], ascending=[False, True]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/synthetic_ran_kpis.csv"))
    parser.add_argument("--output", type=Path, default=Path("outputs/ran_cell_priority.csv"))
    args = parser.parse_args()
    result = analyze_kpis(pd.read_csv(args.input))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(result.head(10).to_string(index=False))
    print(f"\nWrote {len(result)} cell summaries to {args.output}")


if __name__ == "__main__":
    main()
