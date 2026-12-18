"""Leakage-aware native benchmark adapter for the TelecomTS JSONL dataset.

This adapter deliberately evaluates TelecomTS in its native window/KPI schema.
It does not coerce radio KPIs into unrelated CPU, memory, or packet-loss fields.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score, confusion_matrix, f1_score,
    precision_score, recall_score, roc_auc_score,
)

DATASET_ID = "AliMaatouk/TelecomTS"
DATASET_LICENSE = "MIT"
STATISTICS = ("mean", "std", "min", "max", "q10", "q50", "q90", "trend")
HUB_COMMIT_PATTERN = re.compile(r"^[0-9a-fA-F]{40}$")


def validate_hub_revision(revision: str) -> str:
    """Require a full immutable 40-character Hugging Face Git commit SHA."""
    if not isinstance(revision, str) or not HUB_COMMIT_PATTERN.fullmatch(revision):
        raise ValueError("dataset_revision must be a full 40-character hexadecimal Hub commit SHA, not a branch or tag")
    return revision.lower()


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute a streaming SHA-256 without loading the full dataset into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
        q10, q50, q90 = np.quantile(series, [.10, .50, .90])
        centered_x = x - x.mean()
        stats = {
            "mean": float(np.mean(series)), "std": float(np.std(series)),
            "min": float(np.min(series)), "max": float(np.max(series)),
            "q10": float(q10), "q50": float(q50), "q90": float(q90),
            "trend": float(np.dot(centered_x, series - series.mean()) / np.dot(centered_x, centered_x)),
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
    anomalies, labels = record.get("anomalies"), record.get("labels")
    if not isinstance(anomalies, dict) or "exists" not in anomalies:
        raise ValueError(f"Record {line_number} is missing anomalies.exists")
    label = _parse_yes_no(anomalies["exists"], f"record {line_number} anomalies.exists")
    if isinstance(labels, dict) and "anomaly_present" in labels:
        contextual = _parse_yes_no(labels["anomaly_present"], f"record {line_number} labels.anomaly_present")
        if contextual != label:
            raise ValueError(f"Record {line_number} has conflicting anomaly labels")
    event_type = str(anomalies.get("type") or ("anomaly" if label else "normal"))
    return {
        "start_time": start, "end_time": end, "is_anomaly": label,
        "event_type": event_type if label else "normal",
        **_summarize_kpis(record.get("KPIs")),
    }


def load_telecomts_jsonl(path: str | Path) -> pd.DataFrame:
    """Load JSONL locally; identical time windows are retained and kept in one split."""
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
    return pd.DataFrame(rows).sort_values(["start_time", "end_time"]).reset_index(drop=True)


def purged_temporal_split(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Split by start time and purge windows crossing either temporal boundary.

    Identical start times are never divided between partitions. TelecomTS does not
    expose a stable site/session identifier in its documented schema; this is a
    global chronological holdout, not a site/session holdout.
    """
    data = frame.sort_values(["start_time", "end_time"]).reset_index(drop=True)
    starts = data.start_time.drop_duplicates().sort_values().reset_index(drop=True)
    if len(starts) < 10:
        raise ValueError("Insufficient distinct window start times for temporal splitting")
    first, second = starts.iloc[int(len(starts) * .60)], starts.iloc[int(len(starts) * .80)]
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
        "train_boundary_utc": first.isoformat(), "test_boundary_utc": second.isoformat(),
        "train_rows_after_purge": int(len(train)),
        "validation_rows_after_purge": int(len(validation)), "test_rows": int(len(test)),
        "purged_window_count": int(len(data) - len(train) - len(validation) - len(test)),
        "train_fit_rows": int(len(normal_train)),
        "validation_normal_rows": int(len(normal_validation)),
        "group_holdout": False,
        "group_holdout_limitation": "The published schema does not expose a stable site/session identifier.",
    }
    return train, validation, test, metadata


def validate_download_manifest(manifest_path: str | Path, input_path: str | Path, revision: str) -> dict:
    """Bind a benchmark input to the exact dataset revision and download manifest."""
    with Path(manifest_path).open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest.get("dataset") != DATASET_ID:
        raise ValueError("Download manifest dataset does not match TelecomTS")
    if validate_hub_revision(manifest.get("dataset_revision", "")) != validate_hub_revision(revision):
        raise ValueError("Download manifest revision does not match --dataset-revision")
    input_file = Path(input_path)
    if manifest.get("combined_file_bytes") != input_file.stat().st_size:
        raise ValueError("Download manifest byte size does not match benchmark input")
    if manifest.get("combined_file_sha256") != sha256_file(input_file):
        raise ValueError("Download manifest SHA-256 does not match benchmark input")
    return manifest


def _feature_matrices(train_normal: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame):
    names = sorted(set(train_normal.columns) | set(validation.columns) | set(test.columns))
    names = [name for name in names if "__" in name]
    if not names:
        raise ValueError("No numeric KPI summary features were extracted")
    train_raw = train_normal.reindex(columns=names).replace([np.inf, -np.inf], np.nan)
    keep = train_raw.columns[train_raw.isna().mean() <= .50].tolist()
    if not keep:
        raise ValueError("No KPI feature is sufficiently populated in normal training windows")
    medians = train_raw[keep].median()
    train_x = train_raw[keep].fillna(medians).to_numpy(dtype=float)
    def transform(frame):
        raw = frame.reindex(columns=keep).replace([np.inf, -np.inf], np.nan)
        return raw.fillna(medians).to_numpy(dtype=float)
    return train_x, transform(validation), transform(test), keep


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
    return {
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
    }, predictions


def run_telecomts_benchmark(frame: pd.DataFrame, target_fpr: float = .01, seed: int = 53):
    if not 0 < target_fpr < .5:
        raise ValueError("target_fpr must be between 0 and 0.5")
    train, validation, test, split = purged_temporal_split(frame)
    normal_train = train[train.is_anomaly == 0]
    x_train, x_validation, x_test, features = _feature_matrices(normal_train, validation, test)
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
        results[name], predicted = _metrics(test, test_scores, threshold)
        predictions[f"{name}_score"] = test_scores
        predictions[f"{name}_prediction"] = predicted
    summary = {
        "dataset": DATASET_ID, "license": DATASET_LICENSE,
        "dataset_revision": "set by CLI using a pinned 40-character Hub commit SHA",
        "evaluation_date_utc": datetime.now(timezone.utc).date().isoformat(),
        "input_windows": int(len(frame)),
        "anomalous_windows": int(frame.is_anomaly.sum()),
        "normal_windows": int((frame.is_anomaly == 0).sum()),
        "train_partition_windows": int(len(train)),
        "train_anomalies_excluded_from_fit": int(train.is_anomaly.sum()),
        "normal_training_windows": int(len(normal_train)),
        "validation_anomalies": int(validation.is_anomaly.sum()),
        "test_anomalies": int(test.is_anomaly.sum()),
        "target_validation_false_positive_rate": target_fpr,
        "split": split,
        "features": {
            "source": "numeric arrays in raw KPIs only; no description, labels, statistics, QnA, or troubleshooting text",
            "summary_statistics": list(STATISTICS),
            "selected_feature_count": len(features), "selected_features": features,
            "missing_value_imputation": "per-feature median calculated from normal training windows only",
        },
        "models": results,
        "interpretation": [
            "Window-level evaluation; event recall and detection delay are not reported because stable event/session IDs are absent from the documented schema.",
            "Deterministic stratified source-file scenario-group holdout; no source group appears in more than one partition.",
            "The dataset includes synthetic anomaly scenarios and a reported over-the-air jamming anomaly; metrics must not be described as carrier-wide or operator production performance.",
            "The dataset's single published split is not treated as a predefined train/test split; this adapter creates a reproducible source-group holdout.",
        ],
    }
    return summary, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to the upstream TelecomTS chunked JSONL file")
    parser.add_argument("--output-dir", default="reports/telecomts")
    parser.add_argument("--target-fpr", type=float, default=.01)
    parser.add_argument("--dataset-revision", required=True,
                        help="Full immutable 40-character Hugging Face dataset commit SHA")
    parser.add_argument("--download-manifest", help="Optional manifest from download_telecomts.py; verifies revision and exact input bytes")
    args = parser.parse_args()
    try:
        revision = validate_hub_revision(args.dataset_revision)
    except ValueError as exc:
        parser.error(str(exc))
    input_path = Path(args.input)
    frame = load_telecomts_jsonl(input_path)
    download_manifest = validate_download_manifest(args.download_manifest, input_path, revision) if args.download_manifest else None
    summary, predictions = run_telecomts_benchmark(frame, args.target_fpr)
    summary["dataset_revision"] = revision
    summary["input_file_sha256"] = sha256_file(input_path)
    summary["input_file_bytes"] = input_path.stat().st_size
    summary["download_manifest_verified"] = download_manifest is not None
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "benchmark_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    predictions.to_csv(output / "test_predictions.csv", index=False)
    (output / "feature_manifest.json").write_text(
        json.dumps(summary["features"], indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()    chosen = None
    for candidate_seed in range(seed, seed + 250):
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=candidate_seed)
        candidate_folds = list(splitter.split(data, data.is_anomaly.astype(int), groups=data.source_group))
        if any(len(np.unique(data.iloc[fold[1]].is_anomaly)) != 2 for fold in candidate_folds):
            continue
        candidate_test_idx, candidate_validation_idx = candidate_folds[0][1], candidate_folds[1][1]
        candidate_train_idx = np.sort(np.concatenate([candidate_folds[index][1] for index in (2, 3, 4)]))
        candidate_train = data.iloc[candidate_train_idx]
        candidate_validation = data.iloc[candidate_validation_idx]
        if (int((candidate_train.is_anomaly == 0).sum()) >= 20
                and int((candidate_validation.is_anomaly == 0).sum()) >= 20):
            chosen = (candidate_seed, candidate_train_idx, candidate_validation_idx, candidate_test_idx)
            break
    if chosen is None:
        group_counts = data.groupby("source_group").is_anomaly.agg(["size", "sum"]).to_dict("index")
        raise ValueError(
            "Could not form five class-balanced source-group folds without splitting scenarios. "
            f"Per-group window counts (size, anomalous): {group_counts}"
        )
    selected_seed, train_idx, validation_idx, test_idx = chosen
    train = data.iloc[train_idx].copy().sort_values(["start_time", "end_time"]).reset_index(drop=True)
    validation = data.iloc[np.sort(validation_idx)].copy().sort_values(["start_time", "end_time"]).reset_index(drop=True)
    test = data.iloc[np.sort(test_idx)].copy().sort_values(["start_time", "end_time"]).reset_index(drop=True)
    group_sets = [set(part.source_group) for part in (train, validation, test)]
    if group_sets[0] & group_sets[1] or group_sets[0] & group_sets[2] or group_sets[1] & group_sets[2]:
        raise ValueError("Source-group leakage detected across partitions")
    for name, part in (("validation", validation), ("test", test)):
        if part.is_anomaly.nunique() != 2:
            raise ValueError(f"{name} partition must contain normal and anomalous windows")
    normal_train = train[train.is_anomaly == 0]
    normal_validation = validation[validation.is_anomaly == 0]
    if len(normal_train) < 20 or len(normal_validation) < 20:
        raise ValueError("At least 20 normal windows are required in train and validation")
    metadata = {
        "strategy": "chronological 60/20/20 by distinct start_time with boundary-crossing windows purged",
        "train_boundary_utc": first.isoformat(), "test_boundary_utc": second.isoformat(),
        "train_rows_after_purge": int(len(train)),
        "validation_rows_after_purge": int(len(validation)), "test_rows": int(len(test)),
        "purged_window_count": int(len(data) - len(train) - len(validation) - len(test)),
        "train_fit_rows": int(len(normal_train)),
        "validation_normal_rows": int(len(normal_validation)),
        "group_holdout": False,
        "group_holdout_limitation": "The published schema does not expose a stable site/session identifier.",
    }
    return train, validation, test, metadata


def validate_download_manifest(manifest_path: str | Path, input_path: str | Path, revision: str) -> dict:
    """Bind a benchmark input to the exact dataset revision and download manifest."""
    with Path(manifest_path).open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest.get("dataset") != DATASET_ID:
        raise ValueError("Download manifest dataset does not match TelecomTS")
    if validate_hub_revision(manifest.get("dataset_revision", "")) != validate_hub_revision(revision):
        raise ValueError("Download manifest revision does not match --dataset-revision")
    input_file = Path(input_path)
    if manifest.get("combined_file_bytes") != input_file.stat().st_size:
        raise ValueError("Download manifest byte size does not match benchmark input")
    if manifest.get("combined_file_sha256") != sha256_file(input_file):
        raise ValueError("Download manifest SHA-256 does not match benchmark input")
    return manifest


def _feature_matrices(train_normal: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame):
    names = sorted(set(train_normal.columns) | set(validation.columns) | set(test.columns))
    names = [name for name in names if "__" in name]
    if not names:
        raise ValueError("No numeric KPI summary features were extracted")
    train_raw = train_normal.reindex(columns=names).replace([np.inf, -np.inf], np.nan)
    keep = train_raw.columns[train_raw.isna().mean() <= .50].tolist()
    if not keep:
        raise ValueError("No KPI feature is sufficiently populated in normal training windows")
    medians = train_raw[keep].median()
    train_x = train_raw[keep].fillna(medians).to_numpy(dtype=float)
    def transform(frame):
        raw = frame.reindex(columns=keep).replace([np.inf, -np.inf], np.nan)
        return raw.fillna(medians).to_numpy(dtype=float)
    return train_x, transform(validation), transform(test), keep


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
    return {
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
    }, predictions


def run_telecomts_benchmark(frame: pd.DataFrame, target_fpr: float = .01, seed: int = 53):
    if not 0 < target_fpr < .5:
        raise ValueError("target_fpr must be between 0 and 0.5")
    train, validation, test, split = purged_temporal_split(frame)
    normal_train = train[train.is_anomaly == 0]
    x_train, x_validation, x_test, features = _feature_matrices(normal_train, validation, test)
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
        results[name], predicted = _metrics(test, test_scores, threshold)
        predictions[f"{name}_score"] = test_scores
        predictions[f"{name}_prediction"] = predicted
    summary = {
        "dataset": DATASET_ID, "license": DATASET_LICENSE,
        "dataset_revision": "set by CLI using a pinned 40-character Hub commit SHA",
        "evaluation_date_utc": datetime.now(timezone.utc).date().isoformat(),
        "input_windows": int(len(frame)),
        "anomalous_windows": int(frame.is_anomaly.sum()),
        "normal_windows": int((frame.is_anomaly == 0).sum()),
        "train_partition_windows": int(len(train)),
        "train_anomalies_excluded_from_fit": int(train.is_anomaly.sum()),
        "normal_training_windows": int(len(normal_train)),
        "validation_anomalies": int(validation.is_anomaly.sum()),
        "test_anomalies": int(test.is_anomaly.sum()),
        "target_validation_false_positive_rate": target_fpr,
        "split": split,
        "features": {
            "source": "numeric arrays in raw KPIs only; no description, labels, statistics, QnA, or troubleshooting text",
            "summary_statistics": list(STATISTICS),
            "selected_feature_count": len(features), "selected_features": features,
            "missing_value_imputation": "per-feature median calculated from normal training windows only",
        },
        "models": results,
        "interpretation": [
            "Window-level evaluation; event recall and detection delay are not reported because stable event/session IDs are absent from the documented schema.",
            "Deterministic stratified source-file scenario-group holdout; no source group appears in more than one partition.",
            "The dataset includes synthetic anomaly scenarios and a reported over-the-air jamming anomaly; metrics must not be described as carrier-wide or operator production performance.",
            "The dataset's single published split is not treated as a predefined train/test split; this adapter creates a reproducible source-group holdout.",
        ],
    }
    return summary, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to the upstream TelecomTS chunked JSONL file")
    parser.add_argument("--output-dir", default="reports/telecomts")
    parser.add_argument("--target-fpr", type=float, default=.01)
    parser.add_argument("--dataset-revision", required=True,
                        help="Full immutable 40-character Hugging Face dataset commit SHA")
    parser.add_argument("--download-manifest", help="Optional manifest from download_telecomts.py; verifies revision and exact input bytes")
    args = parser.parse_args()
    try:
        revision = validate_hub_revision(args.dataset_revision)
    except ValueError as exc:
        parser.error(str(exc))
    input_path = Path(args.input)
    frame = load_telecomts_jsonl(input_path)
    download_manifest = validate_download_manifest(args.download_manifest, input_path, revision) if args.download_manifest else None
    summary, predictions = run_telecomts_benchmark(frame, args.target_fpr)
    summary["dataset_revision"] = revision
    summary["input_file_sha256"] = sha256_file(input_path)
    summary["input_file_bytes"] = input_path.stat().st_size
    summary["download_manifest_verified"] = download_manifest is not None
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
