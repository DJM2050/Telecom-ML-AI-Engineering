"""Synthetic telecom site-energy regression baseline with strict validation."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

FEATURES = ["traffic_load_mbps", "ambient_temp_c", "active_carriers", "battery_charge_pct"]
TARGET = "energy_kwh"


def make_dataset(rows: int = 1000, seed: int = 41) -> pd.DataFrame:
    if rows < 40:
        raise ValueError("rows must be at least 40")
    rng = np.random.default_rng(seed)
    load = rng.uniform(5, 500, rows)
    temp = rng.uniform(10, 42, rows)
    carriers = rng.integers(2, 13, rows)
    battery = rng.uniform(20, 100, rows)
    energy = 1.8 + .012 * load + .11 * carriers + .035 * (temp - 25).clip(0) + .004 * (100 - battery) + rng.normal(0, .35, rows)
    frame = pd.DataFrame({
        "traffic_load_mbps": load, "ambient_temp_c": temp,
        "active_carriers": carriers, "battery_charge_pct": battery,
        TARGET: energy.clip(.1),
    })
    frame.attrs["synthetic"] = True
    return frame


def validate_dataset(frame: pd.DataFrame) -> None:
    required = FEATURES + [TARGET]
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if frame.empty:
        raise ValueError("Input dataset cannot be empty")
    values = frame[required]
    if not all(pd.api.types.is_numeric_dtype(values[c]) for c in required):
        raise ValueError("All model inputs and target must be numeric")
    if not np.isfinite(values.to_numpy(dtype=float)).all():
        raise ValueError("Model inputs and target must contain only finite values")
    for column in ("traffic_load_mbps", "active_carriers", TARGET):
        if (frame[column] <= 0).any():
            raise ValueError(f"{column} must be greater than zero")
    if not frame["battery_charge_pct"].between(0, 100).all():
        raise ValueError("battery_charge_pct must be between 0 and 100")
    if not frame["ambient_temp_c"].between(-50, 70).all():
        raise ValueError("ambient_temp_c must be between -50 and 70")


def evaluate(frame: pd.DataFrame) -> dict:
    validate_dataset(frame)
    # Generated inputs are IID, so a deterministic random holdout is more appropriate
    # than treating row order as a time axis.
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(
        frame[FEATURES], frame[TARGET], test_size=.20, random_state=42
    )
    model = LinearRegression().fit(X_train, y_train)
    prediction = model.predict(X_test)
    return {
        "model": model, "mae_kwh": float(mean_absolute_error(y_test, prediction)),
        "measured_mean_kwh": float(y_test.mean()), "predicted_mean_kwh": float(prediction.mean()),
        "train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
        "evaluation_mode": "deterministic random holdout for IID synthetic observations",
        "data_classification": "synthetic demonstration data" if frame.attrs.get("synthetic", False) else "user-supplied data",
    }


if __name__ == "__main__":
    frame = make_dataset()
    frame.attrs["synthetic"] = True
    result = evaluate(frame)
    print({k: v for k, v in result.items() if k != "model"})
