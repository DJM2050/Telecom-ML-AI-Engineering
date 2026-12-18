"""Synthetic equipment failure-risk baseline with input and label validation."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import train_test_split

FEATURES = ["temperature_c", "battery_cycles", "runtime_hours", "vibration_mm_s", "alarm_count_7d"]
TARGET = "failure_in_30d"


def make_dataset(rows: int = 1500, seed: int = 31) -> pd.DataFrame:
    if rows < 40:
        raise ValueError("rows must be at least 40")
    rng = np.random.default_rng(seed)
    temp = rng.normal(35, 8, rows).clip(10, 75)
    cycles = rng.integers(0, 1800, rows)
    runtime = rng.uniform(0, 30000, rows)
    vibration = rng.gamma(2, 1, rows).clip(0, 15)
    alarms = rng.poisson(2, rows)
    z = -5 + (temp - 35) * .045 + cycles / 700 * .8 + runtime / 30000 * .8 + vibration * .22 + alarms * .25
    probability = 1 / (1 + np.exp(-z))
    y = rng.binomial(1, probability)
    frame = pd.DataFrame({
        "temperature_c": temp, "battery_cycles": cycles, "runtime_hours": runtime,
        "vibration_mm_s": vibration, "alarm_count_7d": alarms, TARGET: y,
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
    for column in ("battery_cycles", "runtime_hours", "vibration_mm_s", "alarm_count_7d"):
        if (frame[column] < 0).any():
            raise ValueError(f"{column} cannot be negative")
    if not frame["temperature_c"].between(-40, 100).all():
        raise ValueError("temperature_c must be between -40 and 100")
    if not set(frame[TARGET].unique()).issubset({0, 1}):
        raise ValueError(f"{TARGET} must be binary (0 or 1)")
    counts = frame[TARGET].value_counts()
    if len(counts) != 2 or counts.min() < 2:
        raise ValueError("Target must contain at least two examples of each class")


def evaluate(frame: pd.DataFrame) -> dict:
    validate_dataset(frame)
    X, y = frame[FEATURES], frame[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=.25, random_state=42, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=140, max_depth=8, class_weight="balanced", random_state=42
    ).fit(X_train, y_train)
    probability = model.predict_proba(X_test)[:, 1]
    return {
        "model": model, "roc_auc": float(roc_auc_score(y_test, probability)),
        "average_precision": float(average_precision_score(y_test, probability)),
        "train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
        "data_classification": "synthetic demonstration data" if frame.attrs.get("synthetic", False) else "user-supplied labelled data",
    }


if __name__ == "__main__":
    frame = make_dataset()
    frame.attrs["synthetic"] = True
    result = evaluate(frame)
    print({k: v for k, v in result.items() if k != "model"})
