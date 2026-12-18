"""Leakage-aware native benchmark adapter for the TelecomTS JSONL dataset.

This adapter deliberately evaluates TelecomTS in its native window/KPI schema.
It does not coerce radio KPIs into unrelated CPU, memory, or packet-loss fields.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

DATASET_ID = "AliMaatouk/TelecomTS"
DATASET_LICENSE = "MIT"
STATISTICS = ("mean", "std", "min", "max", "q10", "q50", "q90", "trend")


def _parse_yes_no(value: Any, field: str) -> int:
    if isinstance(value, (bool, np.bool_)):
        return int(value)
    normalized = str(value).strip().lower()
    if normalized in {"yes", "true", "1"}:
        return 1
    if normalized in {"no", "false", "0"}:
        return 0
    raise ValueError(f"{field} must be a boolean or Yes/No value")


def _numeric_series(value: Any) -> np.ndarray | None:
    if not isinstance(value, (list, tuple, np.ndarray)) or len(value) < 2:
        return None
    try:
        arr = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        return None
    if arr.ndim != 1 or not np.isfinite(arr).all():
        return None
    return arr


def _summarize_kpis(kpis: Any) -> dict[str, float]:
    if not isinstance(kpis, dict):
        raise ValueError("KPIs must be a mapping of KPI names to numeric arrays")
    features: dict[str, float] = {}
    usable = 0
    for raw_name, values in sorted(kpis.items(), key=lambda item: str(item[0])):
        name = str(raw_name).strip()
        series = _numeric_series(values)
        if not name or series is None:
            continue
        usable += 1
        prefix = name.replace(" ", "_")
        x = np.arange(len(series), dtype=float)
        slope = float(np.polyfit(x, series, 1)[0]) if len(series) > 1 else 0.0
        stats = {
            "mean": float(np.mean(series)),
            "std": float(np.std(series)),
            "min": float(np.min(series)),
            "max": float(np.max(series)),
            "q10": float(np.quantile(series, .10)),
            "q50": float(np.quantile(series, .50)),
            "q90": float(np.quantile(series, .90)),
            "trend": slope,
        }
        for stat, number in stats.items():
            features[f"{prefix}__{stat}"] = number
    if usable < 3:
        raise ValueError("Each TelecomTS window must contain at least three numeric KPI channels")
    return features


def convert_record(record: dict[str, Any], line_number: int = 0) -> dict[str, Any]:
    """Convert one native TelecomTS record to window-level numeric features."""
    if not isinstance(record, dict):
        raise ValueError(f"Record {line_number} must be a JSON object")
    try:
        start = pd.to_datetime(record["start_time"], utc=True, errors="raise")
        end = pd.to_datetime(record["end_time"], utc=True, errors="raise")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Record {line_number} has invalid start_time/end_time") from exc
    if pd.isna(start) or pd.isna(end) or end <= start:
        raise ValueError(f"Record {line_number} must have end_time after start_time")

    anomalies = record.get("anomalies")
    labels = record.get("labels")
    if not isinstance(anomalies, dict) or "exists" not in anomalies:
        raise ValueError(f"Record {line_number} is missing anomalies.exists")
    label = _parse_yes_no(anomalies["exists"], f"record {line_number} anomalies.exists")
    if isinstance(labels, dict) and "anomaly_present" in labels:
        contextual = _parse_yes_no(labels["anomaly_present"], f"record {line_number} labels.anomaly_present")
        if contextual != label:
            raise ValueError(f"Record {line_number} has conflicting anomaly labels")
    event_type = str(anomalies.get("type") or ("anomaly" if label else "normal"))
    row = {
        "start_time": start,
        "end_time": end,
        "is_anomaly": label,
        "event_type": event_type if label else "normal",
        **_summarize_kpis(record.get("KPIs")),
    }
    return row


def load_telecomts_jsonl(path: str | Path) -> pd.DataFrame:
    """Load JSONL without downloading or redistributing the upstream dataset."""
    rows = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number}") from exc
            rows.append(convert_record(record, line_number))
    if len(rows) < 100:
        raise ValueError("At least 100 TelecomTS windows are required for a meaningful time holdout")
    frame = pd.DataFrame(rows).sort_values(["start_time", "end_time"]).reset_index(drop=True)
    if frame.duplicated(["start_time", "end_time"]).any():
        raise ValueError("Duplicate TelecomTS time windows found; resolve duplicates before evaluation")
    return frame


def purged_temporal_split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Split by start time and purge windows crossing either temporal boundary.

    TelecomTS does not expose a stable site/session identifier in its documented
    schema. This is therefore a global chronological holdout, not a site holdout.
    """
    data = frame.sort_values(["start_time", "end_time"]).reset_index(drop=True)
    starts = data.start_time.drop_duplicates().sort_values().reset_index(drop=True)
    if len(starts) < 10:
        raise ValueError("Insufficient distinct window start times for temporal splitting")
    first = starts.iloc[int(len(starts) * .60)]
    second = starts.iloc[int(len(starts) * .80)]
    train = data[(data.start_time < first) & (data.end_time < first)].copy()
    validation = data[(data.start_time >= first) & (data.start_time < second) & (data.end_time < second)].copy()
    test = data[data.start_time >= second].copy()
    if min(len(train), len(validation), len(test)) < 20:
        raise ValueError("Purged temporal partitions are too small; inspect time coverage and overlap")
    if not (train.end_time.max() < validation.start_time.min()
            and validation.end_time.max() < test.start_time.min()):
        raise ValueError("Temporal windows overlap across partitions after purging")
    for name, part in (("validation", validation), ("test", test)):
        if part.is_anomaly.nunique() != 2:
            raise ValueError(f"{name} partition must contain normal and anomalous windows")
    normal_train = train[train.is_anomaly == 0]
    normal_validation = validation[validation.is_anomaly == 0]
    if len(normal_train) < 20 or len(normal_validation) < 20:
        raise ValueError("At least 20 normal windows are required in train and validation")
    metadata = {
        "strategy": "chronological 60/20/20 by distinct start_time with boundary-crossing windows purged",
        "train_boundary_utc": first.isoformat(),
        "test_boundary_utc": second.isoformat(),
        "train_rows_after_purge": int(len(train)),
        "validation_rows_after_purge": int(len(validation)),
        "test_rows": int(len(test)),
        "purged_window_count": int(len(data) - len(train) - len(validation) - len(test)),
        "train_fit_rows": int(len(normal_train)),
        "validation_normal_rows": int(len(normal_validation)),
        "group_holdout": False,
        "group_holdout_limitation": "The published schema does not expose a stable site/session identifier.",
    }
    return train, validation, test, metadata


def _feature_matrices(train_normal: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame):
    feature_names = sorted(set(train_normal.columns) | set(validation.columns) | set(test.columns))
    feature_names = [name for name in feature_names if "__" in name]
    if not feature_names:
        raise ValueError("No numeric KPI summary features were extracted")
    train_raw = train_normal.reindex(columns=feature_names).replace([np.inf, -np.inf], np.nan)
    keep = train_raw.columns[train_raw.isna().mean() <= .50].tolist()
    if not keep:
        raise ValueError("No KPI feature is sufficiently populated in normal training windows")
    medians = train_raw[keep].median()
    train_x = train_raw[keep].fillna(medians).to_numpy(dtype=float)
    def transform(frame):
        raw = frame.reindex(columns=keep).replace([np.inf, -np.inf], np.nan)
        return raw.fillna(medians).to_numpy(dtype=float)
    return train_x, transform(validation), transform(test), keep, medians.to_dict()


class RobustWindowDetector:
    """Robust maximum absolute z-score over training-normal KPI summaries."""
    def fit(self, values: np.ndarray):
        self.center_ = np.median(values, axis=0)
        mad = np.median(np.abs(values - self.center_), axis=0)
        fallback = np.std(values, axis=0)
        self.scale_ = np.where(mad > 1e-9, 1.4826 * mad, np.maximum(fallback, 1e-9))
        return self

    def score_samples(self, values: np.ndarray) -> np.ndarray:
        return np.max(np.abs((values - self.center_) / self.scale_), axis=1)


def _metrics(frame: pd.DataFrame, scores: np.ndarray, threshold: float) -> tuple[dict, np.ndarray]:
    y = frame.is_anomaly.to_numpy(dtype=int)
    predictions = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, predictions, labels=[0, 1]).ravel()
    result = {
        "threshold": float(threshold),
        "precision": float(precision_score(y, predictions, zero_division=0)),
        "recall": float(recall_score(y, predictions, zero_division=0)),
        "f1": float(f1_score(y, predictions, zero_division=0)),
        "average_precision": float(average_precision_score(y, scores)),
        "roc_auc": float(roc_auc_score(y, scores)),
        "true_positives": int(tp), "false_positives": int(fp),
        "true_negatives": int(tn), "false_negatives": int(fn),
        "false_alerts_per_1000_normal_windows": float(fp / (y == 0).sum() * 1000),
        "evaluation_unit": "window",
    }
    return result, predictions


def run_telecomts_benchmark(frame: pd.DataFrame, target_fpr: float = .01, seed: int = 53):
    if not 0 < target_fpr < .5:
        raise ValueError("target_fpr must be between 0 and 0.5")
    train, validation, test, split = purged_temporal_split(frame)
    normal_train = train[train.is_anomaly == 0]
    normal_validation = validation[validation.is_anomaly == 0]
    x_train, x_validation, x_test, features, medians = _feature_matrices(normal_train, validation, test)
    models = {
        "robust_window_mad": RobustWindowDetector().fit(x_train),
        "isolation_forest": IsolationForest(
            n_estimators=300, contamination="auto", random_state=seed, n_jobs=-1
        ).fit(x_train),
    }
    results, predictions = {}, test[["start_time", "end_time", "is_anomaly", "event_type"]].copy()
    for name, model in models.items():
        val_scores = model.score_samples(x_validation) if name == "robust_window_mad" else -model.score_samples(x_validation)
        test_scores = model.score_samples(x_test) if name == "robust_window_mad" else -model.score_samples(x_test)
        normal_scores = val_scores[validation.is_anomaly.to_numpy() == 0]
        threshold = float(np.quantile(normal_scores, 1 - target_fpr, method="higher"))
        metrics, predicted = _metrics(test, test_scores, threshold)
        results[name] = metrics
        predictions[f"{name}_score"] = test_scores
        predictions[f"{name}_prediction"] = predicted
    summary = {
        "dataset": DATASET_ID,
        "license": DATASET_LICENSE,
        "dataset_revision": "user-supplied; pin an immutable Hub revision for publication",
        "evaluation_date_utc": date.today().isoformat(),
        "input_windows": int(len(frame)),
        "anomalous_windows": int(frame.is_anomaly.sum()),
        "normal_windows": int((frame.is_anomaly == 0).sum()),
        "train_anomalies_not_used_for_fit": int(train.is_anomaly.sum()),
        "validation_anomalies": int(validation.is_anomaly.sum()),
        "test_anomalies": int(test.is_anomaly.sum()),
        "target_validation_false_positive_rate": target_fpr,
        "split": split,
        "features": {
            "source": "numeric arrays in raw KPIs only; no description, labels, statistics, QnA, or troubleshooting text",
            "summary_statistics": list(STATISTICS),
            "selected_feature_count": len(features),
            "selected_features": features,
            "missing_value_imputation": "per-feature median calculated from normal training windows only",
        },
        "models": results,
        "interpretation": [
            "Window-level evaluation; event recall and detection delay are not reported because stable event/session IDs are absent from the documented schema.",
            "Global chronological holdout with boundary-crossing windows purged; not a site/session group holdout.",
            "The dataset includes synthetic anomaly scenarios and a reported over-the-air jamming anomaly; metrics must not be described as carrier-wide or operator production performance.",
            "The dataset's single published split is not treated as a predefined train/test split; this adapter creates its own time-ordered holdout.",
        ],
    }
    return summary, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to the upstream TelecomTS chunked JSONL file")
    parser.add_argument("--output-dir", default="reports/telecomts")
    parser.add_argument("--target-fpr", type=float, default=.01)
    parser.add_argument("--dataset-revision", default="main", help="Record the exact Hugging Face revision used")
    args = parser.parse_args()
    frame = load_telecomts_jsonl(args.input)
    summary, predictions = run_telecomts_benchmark(frame, args.target_fpr)
    summary["dataset_revision"] = args.dataset_revision
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    predictions.to_csv(output / "test_predictions.csv", index=False)
    (output / "feature_manifest.json").write_text(
        json.dumps(summary["features"], indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
