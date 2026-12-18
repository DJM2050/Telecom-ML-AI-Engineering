"""Synthetic alarm triage classifier with strict input validation.

All generated observations are simulated. Metrics are a software baseline, not
field performance or evidence of operator-wide fault prediction.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

FEATURES = ["alarm_count_15m", "critical_alarm_count", "utilization_pct", "packet_loss_pct", "availability_pct"]
TARGET = "fault_within_window"


def make_dataset(rows: int = 1200, seed: int = 17) -> pd.DataFrame:
    if rows < 40:
        raise ValueError("rows must be at least 40")
    rng = np.random.default_rng(seed)
    alarm = rng.poisson(3, rows)
    critical = rng.binomial(np.minimum(alarm, 8), 0.18)
    util = rng.uniform(20, 100, rows)
    loss = rng.gamma(1.2, 0.8, rows).clip(0, 10)
    avail = (100 - rng.gamma(1.3, 0.7, rows) - critical * 1.5 - loss * 0.5).clip(80, 100)
    logit = -4 + 0.22 * alarm + 0.75 * critical + 0.035 * (util - 65).clip(0) + 0.55 * loss + (99 - avail) * 0.3
    probability = 1 / (1 + np.exp(-logit))
    label = rng.binomial(1, probability)
    frame = pd.DataFrame({
        "alarm_count_15m": alarm, "critical_alarm_count": critical,
        "utilization_pct": util, "packet_loss_pct": loss,
        "availability_pct": avail, TARGET: label,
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
    if (frame[["alarm_count_15m", "critical_alarm_count", "packet_loss_pct"]] < 0).any().any():
        raise ValueError("Alarm counts and packet loss cannot be negative")
    if (frame["critical_alarm_count"] > frame["alarm_count_15m"]).any():
        raise ValueError("critical_alarm_count cannot exceed alarm_count_15m")
    for column in ("utilization_pct", "availability_pct", "packet_loss_pct"):
        if not frame[column].between(0, 100).all():
            raise ValueError(f"{column} must be between 0 and 100")
    if not set(frame[TARGET].unique()).issubset({0, 1}):
        raise ValueError(f"{TARGET} must be binary (0 or 1)")
    counts = frame[TARGET].value_counts()
    if len(counts) != 2 or counts.min() < 2:
        raise ValueError("Target must contain at least two examples of each class")


def train_and_evaluate(frame: pd.DataFrame) -> dict:
    validate_dataset(frame)
    X, y = frame[FEATURES], frame[TARGET].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    model = RandomForestClassifier(
        n_estimators=120, max_depth=7, class_weight="balanced", random_state=42
    )
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    return {
        "model": model,
        "report": classification_report(y_test, pred, output_dict=True, zero_division=0),
        "feature_importance": dict(zip(FEATURES, model.feature_importances_)),
        "train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
        "data_classification": "synthetic demonstration data" if frame.attrs.get("synthetic", False) else "user-supplied labelled data",
    }


if __name__ == "__main__":
    frame = make_dataset()
    frame.attrs["synthetic"] = True
    result = train_and_evaluate(frame)
    print(result["report"])
