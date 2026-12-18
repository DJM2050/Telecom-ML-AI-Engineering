"""Synthetic QoS degradation classifier with strict schema and range validation."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import train_test_split

FEATURES = ["latency_ms", "downlink_mbps", "packet_loss_pct", "jitter_ms", "session_success_pct"]
TARGET = "qos_degraded"


def make_dataset(rows: int = 1400, seed: int = 67) -> pd.DataFrame:
    if rows < 40:
        raise ValueError("rows must be at least 40")
    rng = np.random.default_rng(seed)
    latency = rng.gamma(2, 25, rows)
    speed = rng.gamma(3, 18, rows)
    loss = rng.gamma(1.1, .5, rows).clip(0, 10)
    jitter = rng.gamma(2, 4, rows)
    success = (100 - rng.gamma(1.5, 1.1, rows) - loss * .5).clip(80, 100)
    z = -4 + latency * .035 - speed * .035 + loss * .8 + jitter * .07 + (98 - success) * .3
    probability = 1 / (1 + np.exp(-z))
    y = rng.binomial(1, probability)
    frame = pd.DataFrame({
        "latency_ms": latency, "downlink_mbps": speed, "packet_loss_pct": loss,
        "jitter_ms": jitter, "session_success_pct": success, TARGET: y,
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
    for column in ("latency_ms", "downlink_mbps", "packet_loss_pct", "jitter_ms"):
        if (frame[column] < 0).any():
            raise ValueError(f"{column} cannot be negative")
    for column in ("packet_loss_pct", "session_success_pct"):
        if not frame[column].between(0, 100).all():
            raise ValueError(f"{column} must be between 0 and 100")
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
    model = HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, random_state=42).fit(X_train, y_train)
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
