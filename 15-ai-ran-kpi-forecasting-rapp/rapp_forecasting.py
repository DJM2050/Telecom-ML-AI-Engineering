"""Synthetic KPM-style RAN KPI forecasting and advisory candidate generation.

Simulation-first portfolio example. No O-RAN A1/E2 interfaces or network-control
capability are implemented. Input observations are daily per site/cell.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

REQUIRED = {
    "site_id", "cell_id", "timestamp", "prb_utilization_pct",
    "dl_throughput_mbps", "active_ues", "availability_pct",
}
FEATURES = ["lag_1", "lag_7", "rolling_mean_7", "day_of_week"]
DAILY_INTERVAL = pd.Timedelta(days=1)


class AdvisoryCandidate(BaseModel):
    """Runtime-validated, non-executable advisory output contract."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1.0"]
    candidate_id: str = Field(min_length=1)
    site_id: str = Field(min_length=1)
    cell_id: str = Field(min_length=1)
    metric: Literal["prb_utilization_pct"]
    predicted_value: float = Field(ge=0, le=100)
    threshold: float = Field(ge=0, le=100)
    recommendation: str = Field(min_length=1)
    status: Literal["advisory"]
    approval_required: Literal[True]
    source_window_end: datetime

    @field_validator("source_window_end")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("source_window_end must include a timezone")
        return value


def make_synthetic_kpm_data(days: int = 120, sites: int = 3, seed: int = 51) -> pd.DataFrame:
    if days < 35 or sites < 1:
        raise ValueError("days must be >= 35 and sites must be >= 1")
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-01-01", periods=days, freq="D", tz="UTC")
    rows = []
    for site_idx in range(sites):
        site = f"SITE-{site_idx + 1:03d}"
        cell = f"CELL-{site_idx + 1:03d}-A"
        phase = site_idx * 0.7
        trend = np.linspace(0, 12 + site_idx, days)
        weekly = 11 * np.sin(2 * np.pi * np.arange(days) / 7 + phase)
        noise = rng.normal(0, 3.5, days)
        prb = np.clip(48 + trend + weekly + noise, 5, 98)
        for i, timestamp in enumerate(dates):
            rows.append({
                "site_id": site,
                "cell_id": cell,
                "timestamp": timestamp.isoformat(),
                "prb_utilization_pct": round(float(prb[i]), 3),
                "dl_throughput_mbps": round(float(max(1, 180 - 1.35 * prb[i] + rng.normal(0, 5))), 3),
                "active_ues": int(max(0, round(30 + prb[i] * 2.1 + rng.normal(0, 8)))),
                "availability_pct": round(float(np.clip(99.6 + rng.normal(0, 0.15), 98.5, 100)), 3),
            })
    return pd.DataFrame(rows)


def validate_kpm_data(frame: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("KPM input must contain at least one observation")
    data = frame[list(sorted(REQUIRED))].copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="coerce")
    if data["timestamp"].isna().any():
        raise ValueError("timestamp contains invalid values")
    for col in ("site_id", "cell_id"):
        if not data[col].map(lambda value: isinstance(value, str) and bool(value.strip())).all():
            raise ValueError(f"{col} must contain non-empty string identifiers")
    if data.duplicated(["site_id", "cell_id", "timestamp"]).any():
        raise ValueError("duplicate site_id/cell_id/timestamp records")
    for col in ["prb_utilization_pct", "dl_throughput_mbps", "active_ues", "availability_pct"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
        if data[col].isna().any() or not np.isfinite(data[col]).all():
            raise ValueError(f"{col} must contain finite numeric values")
    if not data["prb_utilization_pct"].between(0, 100).all():
        raise ValueError("prb_utilization_pct must be within [0, 100]")
    if not data["availability_pct"].between(0, 100).all():
        raise ValueError("availability_pct must be within [0, 100]")
    if (data["dl_throughput_mbps"] < 0).any() or (data["active_ues"] < 0).any():
        raise ValueError("throughput and active_ues cannot be negative")
    if not np.equal(data["active_ues"] % 1, 0).all():
        raise ValueError("active_ues must contain integer counts")
    data = data.sort_values(["site_id", "cell_id", "timestamp"]).reset_index(drop=True)
    for (site_id, cell_id), group in data.groupby(["site_id", "cell_id"], sort=False):
        intervals = group["timestamp"].diff().dropna()
        if not intervals.eq(DAILY_INTERVAL).all():
            raise ValueError(
                f"{site_id}/{cell_id} must have exactly one daily observation per UTC day; "
                "resample source KPMs to daily aggregates before using this baseline"
            )
    return data


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    data = validate_kpm_data(frame)
    groups = data.groupby(["site_id", "cell_id"], sort=False)["prb_utilization_pct"]
    data["lag_1"] = groups.shift(1)
    data["lag_7"] = groups.shift(7)
    data["rolling_mean_7"] = groups.transform(lambda series: series.shift(1).rolling(7).mean())
    data["day_of_week"] = data["timestamp"].dt.day_of_week
    return data.dropna(subset=FEATURES).reset_index(drop=True)


def evaluate_forecaster(frame: pd.DataFrame) -> dict:
    features = build_features(frame)
    unique_dates = sorted(features["timestamp"].drop_duplicates().tolist())
    if len(unique_dates) < 10:
        raise ValueError("at least 10 feature-ready dates are required")
    split_idx = max(1, min(len(unique_dates) - 1, int(len(unique_dates) * 0.8)))
    cutoff = unique_dates[split_idx]
    train = features[features["timestamp"] < cutoff]
    test = features[features["timestamp"] >= cutoff].copy()
    if train.empty or test.empty:
        raise ValueError("chronological split produced an empty partition")
    model = Ridge(alpha=2.0)
    model.fit(train[FEATURES], train["prb_utilization_pct"])
    test["ridge_forecast"] = model.predict(test[FEATURES]).clip(0, 100)
    test["seasonal_naive"] = test["lag_7"].clip(0, 100)
    actual = test["prb_utilization_pct"]
    return {
        "model": model,
        "cutoff": pd.Timestamp(cutoff),
        "ridge_mae": float(mean_absolute_error(actual, test["ridge_forecast"])),
        "ridge_rmse": float(np.sqrt(mean_squared_error(actual, test["ridge_forecast"]))),
        "naive_mae": float(mean_absolute_error(actual, test["seasonal_naive"])),
        "naive_rmse": float(np.sqrt(mean_squared_error(actual, test["seasonal_naive"]))),
        "holdout": test[["site_id", "cell_id", "timestamp", "prb_utilization_pct", "ridge_forecast", "seasonal_naive"]].reset_index(drop=True),
    }


def create_advisory_candidates(frame: pd.DataFrame, model: Ridge, threshold: float = 80.0) -> list[dict]:
    if not 0 <= threshold <= 100:
        raise ValueError("threshold must be within [0, 100]")
    features = build_features(frame)
    latest = (
        features.sort_values(["site_id", "cell_id", "timestamp"])
        .groupby(["site_id", "cell_id"], sort=False)
        .tail(1).copy()
    )
    latest["predicted"] = np.clip(model.predict(latest[FEATURES]), 0, 100)
    candidates = []
    for row in latest.sort_values(["site_id", "cell_id"]).itertuples(index=False):
        value = round(float(row.predicted), 3)
        candidate = AdvisoryCandidate(
            schema_version="1.0",
            candidate_id=f"advisory-{row.site_id}-{row.cell_id}-{row.timestamp.strftime('%Y%m%d')}",
            site_id=row.site_id,
            cell_id=row.cell_id,
            metric="prb_utilization_pct",
            predicted_value=value,
            threshold=float(threshold),
            recommendation=(
                "Review capacity, traffic distribution, and neighbor-cell options."
                if value >= threshold else
                "Continue monitoring; no threshold-based review is indicated."
            ),
            status="advisory",
            approval_required=True,
            source_window_end=row.timestamp.to_pydatetime(),
        )
        candidates.append(candidate.model_dump(mode="json"))
    return candidates


def run_demo(output_dir: str | Path | None = None) -> dict:
    data = make_synthetic_kpm_data()
    result = evaluate_forecaster(data)
    candidates = create_advisory_candidates(data, result["model"])
    summary = {
        "evaluation": {
            "holdout_start": result["cutoff"].isoformat(),
            "ridge_mae": round(result["ridge_mae"], 4),
            "ridge_rmse": round(result["ridge_rmse"], 4),
            "seasonal_naive_mae": round(result["naive_mae"], 4),
            "seasonal_naive_rmse": round(result["naive_rmse"], 4),
            "holdout_rows": len(result["holdout"]),
        },
        "advisory_candidates": candidates,
        "execution_boundary": "advisory_only_no_network_write_path",
    }
    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        result["holdout"].to_csv(out / "holdout_predictions.csv", index=False)
        (out / "advisory_candidates.json").write_text(json.dumps(candidates, indent=2), encoding="utf-8")
        (out / "evaluation_summary.json").write_text(json.dumps(summary["evaluation"], indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    result = run_demo("15-ai-ran-kpi-forecasting-rapp/reports/latest")
    print(json.dumps(result, indent=2))
