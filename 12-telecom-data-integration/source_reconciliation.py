"""Reconcile separate telecom domain CSV feeds into a canonical site/day dataset."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

KEYS = ["date", "site_id"]
SOURCES = {
    "ran": {
        "required": KEYS + ["region", "availability_pct", "accessibility_pct",
                            "retainability_pct", "prb_utilization_pct"],
        "columns": ["region", "availability_pct", "accessibility_pct",
                    "retainability_pct", "prb_utilization_pct"],
    },
    "transport": {
        "required": KEYS + ["latency_ms", "packet_loss_pct"],
        "columns": ["latency_ms", "packet_loss_pct"],
    },
    "energy": {
        "required": KEYS + ["energy_kwh_day"],
        "columns": ["energy_kwh_day"],
    },
    "operations": {
        "required": KEYS + ["open_critical_alarms", "open_tickets"],
        "columns": ["open_critical_alarms", "open_tickets"],
    },
}


def load_source(path: str | Path, source: str) -> pd.DataFrame:
    """Read and validate one source feed; do not impute absent measurements."""
    if source not in SOURCES:
        raise ValueError(f"Unsupported source: {source}")
    frame = pd.read_csv(path)
    required = SOURCES[source]["required"]
    missing = sorted(set(required).difference(frame.columns))
    if missing:
        raise ValueError(f"{source} feed missing columns: {missing}")
    frame = frame[required].copy()
    parsed_dates = pd.to_datetime(frame["date"], errors="coerce")
    if parsed_dates.isna().any():
        raise ValueError(f"{source} feed contains invalid or missing dates")
    frame["date"] = parsed_dates.dt.strftime("%Y-%m-%d")
    if frame[KEYS].isna().any().any():
        raise ValueError(f"{source} feed contains null join keys")
    frame["site_id"] = frame["site_id"].astype(str).str.strip()
    if (frame["site_id"] == "").any():
        raise ValueError(f"{source} feed contains blank site_id")
    if frame.duplicated(KEYS).any():
        duplicates = frame.loc[frame.duplicated(KEYS, keep=False), KEYS].to_dict("records")
        raise ValueError(f"{source} feed has duplicate site/day keys: {duplicates[:5]}")
    for col in SOURCES[source]["columns"]:
        if col == "region":
            if frame[col].isna().any() or (frame[col].astype(str).str.strip() == "").any():
                raise ValueError("ran feed contains blank region values")
            continue
        frame[col] = pd.to_numeric(frame[col], errors="raise")
    if source == "ran":
        for col in ["availability_pct", "accessibility_pct", "retainability_pct", "prb_utilization_pct"]:
            if not frame[col].dropna().between(0, 100).all():
                raise ValueError(f"{source}.{col} must be between 0 and 100")
    if source == "transport":
        if (frame[["latency_ms", "packet_loss_pct"]] < 0).any().any():
            raise ValueError("transport latency and packet loss cannot be negative")
        if (frame["packet_loss_pct"] > 100).any():
            raise ValueError("transport.packet_loss_pct cannot exceed 100")
    if source == "energy" and (frame["energy_kwh_day"] < 0).any():
        raise ValueError("energy.energy_kwh_day cannot be negative")
    if source == "operations":
        values = frame[["open_critical_alarms", "open_tickets"]]
        if (values < 0).any().any() or (values % 1 != 0).any().any():
            raise ValueError("operations counts must be non-negative integers")
    return frame


def reconcile_sources(source_paths: dict[str, str | Path]) -> tuple[pd.DataFrame, dict]:
    """Outer-join available source feeds and report coverage and missingness."""
    if not source_paths:
        raise ValueError("At least one source feed is required")
    unknown = set(source_paths).difference(SOURCES)
    if unknown:
        raise ValueError(f"Unsupported sources: {sorted(unknown)}")
    merged = None
    source_stats = {}
    for source in SOURCES:
        if source not in source_paths:
            continue
        frame = load_source(source_paths[source], source)
        source_stats[source] = {"records": int(len(frame)), "unique_site_days": int(len(frame))}
        frame[f"has_{source}"] = True
        merged = frame if merged is None else merged.merge(
            frame, on=KEYS, how="outer", validate="one_to_one"
        )
    assert merged is not None
    for source in SOURCES:
        flag = f"has_{source}"
        if flag not in merged:
            merged[flag] = False
        else:
            merged[flag] = merged[flag].fillna(False).astype(bool)
    if "region" not in merged:
        merged["region"] = pd.NA
    merged = merged.sort_values(KEYS).reset_index(drop=True)
    measurement_columns = [c for spec in SOURCES.values() for c in spec["columns"] if c != "region"]
    missing_by_column = {
        col: int(merged[col].isna().sum()) if col in merged else int(len(merged))
        for col in measurement_columns
    }
    coverage = {
        source: int(merged[f"has_{source}"].sum())
        for source in SOURCES
    }
    merged["source_count"] = merged[[f"has_{s}" for s in SOURCES]].sum(axis=1).astype(int)
    report = {
        "rows_reconciled": int(len(merged)),
        "source_record_counts": source_stats,
        "site_day_coverage_by_source": coverage,
        "missing_measurements_by_column": missing_by_column,
        "complete_source_rows": int((merged["source_count"] == len(SOURCES)).sum()),
        "partial_source_rows": int((merged["source_count"] < len(SOURCES)).sum()),
        "join_policy": "outer join on normalized date and site_id",
        "imputation_policy": "none; missing source measurements remain null",
        "data_classification": "source-provided; verify authorization and sensitivity before use",
    }
    return merged, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for source in SOURCES:
        parser.add_argument(f"--{source}", help=f"Path to {source} CSV feed")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    paths = {name: getattr(args, name) for name in SOURCES if getattr(args, name)}
    merged, report = reconcile_sources(paths)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    merged.to_csv(args.output_dir / "canonical_site_day.csv", index=False)
    (args.output_dir / "data_quality_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(f"Reconciled {report['rows_reconciled']} site/day records.")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
