"""Synthetic daily traffic forecasting with chronological one-step-ahead holdout."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

REQUIRED = {"day", "traffic_gb"}


def make_series(days: int = 240, seed: int = 23) -> pd.DataFrame:
    if days < 60:
        raise ValueError("days must be at least 60 for a stable lagged holdout")
    rng = np.random.default_rng(seed)
    t = np.arange(days)
    traffic = 120 + 0.18 * t + 18 * np.sin(2 * np.pi * t / 7) + 9 * np.sin(2 * np.pi * t / 30) + rng.normal(0, 5, days)
    frame = pd.DataFrame({"day": pd.date_range("2026-01-01", periods=days, freq="D"), "traffic_gb": traffic.clip(1)})
    frame.attrs["synthetic"] = True
    return frame


def _validate_series(frame: pd.DataFrame) -> pd.DataFrame:
    missing = sorted(REQUIRED - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if frame.empty:
        raise ValueError("Input series cannot be empty")
    data = frame[["day", "traffic_gb"]].copy()
    data["day"] = pd.to_datetime(data["day"], errors="coerce")
    data["traffic_gb"] = pd.to_numeric(data["traffic_gb"], errors="coerce")
    if data["day"].isna().any() or data["traffic_gb"].isna().any():
        raise ValueError("Dates and traffic values must be valid and non-null")
    if not np.isfinite(data["traffic_gb"].to_numpy(dtype=float)).all():
        raise ValueError("Traffic values must be finite")
    if (data["traffic_gb"] < 0).any():
        raise ValueError("traffic_gb cannot be negative")
    if data["day"].duplicated().any() or not data["day"].is_monotonic_increasing:
        raise ValueError("Dates must be unique and strictly chronological")
    return data


def make_features(frame: pd.DataFrame) -> pd.DataFrame:
    data = _validate_series(frame)
    for lag in (1, 7, 14, 28):
        data[f"lag_{lag}"] = data.traffic_gb.shift(lag)
    data["dow"] = data.day.dt.day_of_week
    data["trend"] = np.arange(len(data))
    return data.dropna().reset_index(drop=True)


def evaluate_forecast(frame: pd.DataFrame) -> dict:
    data = make_features(frame)
    split = int(len(data) * 0.8)
    if split < 10 or len(data) - split < 5:
        raise ValueError("Insufficient lagged observations for train/test evaluation")
    train, test = data.iloc[:split], data.iloc[split:]
    columns = [c for c in data.columns if c.startswith("lag_")] + ["dow", "trend"]
    model = Ridge(alpha=2.0).fit(train[columns], train.traffic_gb)
    prediction = model.predict(test[columns])
    return {
        "model": model,
        "mae": float(mean_absolute_error(test.traffic_gb, prediction)),
        "rmse": float(np.sqrt(mean_squared_error(test.traffic_gb, prediction))),
        "predictions": pd.DataFrame({"day": test.day, "actual": test.traffic_gb, "forecast": prediction}),
        "train_rows": int(len(train)), "test_rows": int(len(test)),
        "evaluation_mode": "chronological rolling one-step-ahead; prior observed test values are available as lag inputs",
        "data_classification": "synthetic demonstration data" if frame.attrs.get("synthetic", False) else "user-supplied time series",
    }


if __name__ == "__main__":
    frame = make_series()
    frame.attrs["synthetic"] = True
    result = evaluate_forecast(frame)
    print(f"MAE={result['mae']:.2f} GB; RMSE={result['rmse']:.2f} GB")
    print(result["predictions"].tail())
