"""Synthetic alarm triage classifier; all data is simulated."""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

FEATURES = ["alarm_count_15m", "critical_alarm_count", "utilization_pct", "packet_loss_pct", "availability_pct"]

def make_dataset(rows: int = 1200, seed: int = 17) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    alarm = rng.poisson(3, rows)
    critical = rng.binomial(np.minimum(alarm, 8), 0.18)
    util = rng.uniform(20, 100, rows)
    loss = rng.gamma(1.2, 0.8, rows).clip(0, 10)
    avail = (100 - rng.gamma(1.3, 0.7, rows) - critical * 1.5 - loss * 0.5).clip(80, 100)
    logit = -4 + 0.22 * alarm + 0.75 * critical + 0.035 * (util - 65).clip(0) + 0.55 * loss + (99-avail)*0.3
    probability = 1 / (1 + np.exp(-logit))
    label = rng.binomial(1, probability)
    return pd.DataFrame(dict(zip(FEATURES, [alarm, critical, util, loss, avail])),).assign(fault_within_window=label)

def train_and_evaluate(frame: pd.DataFrame) -> dict:
    X, y = frame[FEATURES], frame["fault_within_window"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    model = RandomForestClassifier(n_estimators=120, max_depth=7, class_weight="balanced", random_state=42)
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    return {"model": model, "report": classification_report(y_test, pred, output_dict=True, zero_division=0),
            "feature_importance": dict(zip(FEATURES, model.feature_importances_))}

if __name__ == "__main__":
    result = train_and_evaluate(make_dataset())
    print(classification_report(make_dataset()["fault_within_window"], result["model"].predict(make_dataset()[FEATURES]), zero_division=0))
