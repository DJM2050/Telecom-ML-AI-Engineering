"""Integrated, explainable network-assurance pipeline using synthetic data only."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = {
    "date", "site_id", "region", "availability_pct", "accessibility_pct",
    "retainability_pct", "prb_utilization_pct", "latency_ms",
    "packet_loss_pct", "energy_kwh_day", "open_critical_alarms",
    "open_tickets",
}


def generate_dataset(sites: int = 30, days: int = 30, seed: int = 111) -> pd.DataFrame:
    """Create deterministic synthetic daily site-level assurance observations."""
    if sites < 1 or days < 1:
        raise ValueError("sites and days must be positive")
    rng = np.random.default_rng(seed)
    regions = ["North", "South", "East", "West", "Central"]
    rows = []
    for i in range(sites):
        site = f"SITE-{i + 1:04d}"
        degraded = i % 8 == 0
        for day in pd.date_range("2026-10-01", periods=days, freq="D"):
            stress = float(degraded) * (1.0 + 0.5 * (day.day % 5 == 0))
            rows.append({
                "date": day.date().isoformat(),
                "site_id": site,
                "region": regions[i % len(regions)],
                "availability_pct": round(float(np.clip(99.6 - 2.0 * stress + rng.normal(0, .18), 90, 100)), 3),
                "accessibility_pct": round(float(np.clip(99.4 - 2.5 * stress + rng.normal(0, .25), 85, 100)), 3),
                "retainability_pct": round(float(np.clip(99.5 - 2.2 * stress + rng.normal(0, .22), 85, 100)), 3),
                "prb_utilization_pct": round(float(np.clip(65 + 18 * stress + rng.normal(0, 7), 5, 100)), 3),
                "latency_ms": round(float(np.clip(32 + 55 * stress + rng.normal(0, 8), 1, 500)), 3),
                "packet_loss_pct": round(float(np.clip(.15 + .9 * stress + rng.normal(0, .15), 0, 10)), 3),
                "energy_kwh_day": round(float(np.clip(38 + 5 * stress + rng.normal(0, 2), 5, 150)), 3),
                "open_critical_alarms": int(max(0, rng.poisson(.15 + 2.2 * stress))),
                "open_tickets": int(max(0, rng.poisson(.8 + 2.0 * stress))),
            })
    return pd.DataFrame(rows)


def prioritize_sites(frame: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily observations and calculate a transparent 0-100 risk score."""
    missing = REQUIRED.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("Input dataset is empty")
    data = frame.copy()
    numeric = sorted(REQUIRED - {"date", "site_id", "region"})
    if data[numeric].isna().any().any():
        raise ValueError("Numeric assurance indicators cannot contain null values")
    bounded = ["availability_pct", "accessibility_pct", "retainability_pct",
               "prb_utilization_pct", "packet_loss_pct"]
    for col in bounded:
        upper = 10 if col == "packet_loss_pct" else 100
        if not data[col].between(0, upper).all():
            raise ValueError(f"{col} must be between 0 and {upper}")
    if (data[["latency_ms", "energy_kwh_day", "open_critical_alarms", "open_tickets"]] < 0).any().any():
        raise ValueError("Latency, energy, alarms and tickets cannot be negative")
    if data[["site_id", "region", "date"]].isna().any().any():
        raise ValueError("Site, region and date identifiers cannot be null")

    agg = data.groupby(["site_id", "region"], as_index=False).agg(
        observations=("date", "count"),
        availability_pct=("availability_pct", "mean"),
        accessibility_pct=("accessibility_pct", "mean"),
        retainability_pct=("retainability_pct", "mean"),
        prb_utilization_pct=("prb_utilization_pct", "mean"),
        latency_ms=("latency_ms", "mean"),
        packet_loss_pct=("packet_loss_pct", "mean"),
        energy_kwh_day=("energy_kwh_day", "mean"),
        open_critical_alarms=("open_critical_alarms", "max"),
        open_tickets=("open_tickets", "max"),
    )
    # Normalize each signal to 0-100. Weights are illustrative policy settings.
    agg["ran_risk"] = (
        (100 - agg.availability_pct) * .35
        + (100 - agg.accessibility_pct) * .20
        + (100 - agg.retainability_pct) * .20
        + agg.prb_utilization_pct * .25
    ).clip(0, 100)
    agg["transport_risk"] = (
        (agg.latency_ms / 200 * 100).clip(0, 100) * .65
        + (agg.packet_loss_pct / 5 * 100).clip(0, 100) * .35
    )
    agg["operations_risk"] = (
        (agg.open_critical_alarms / 5 * 100).clip(0, 100) * .7
        + (agg.open_tickets / 10 * 100).clip(0, 100) * .3
    )
    agg["energy_risk"] = ((agg.energy_kwh_day - 30) / 50 * 100).clip(0, 100)
    agg["priority_score"] = (
        agg.ran_risk * .40 + agg.transport_risk * .25
        + agg.operations_risk * .25 + agg.energy_risk * .10
    ).round(2)
    agg["priority"] = pd.cut(
        agg.priority_score, [-float("inf"), 20, 40, 60, float("inf")],
        labels=["Routine", "Monitor", "High", "Critical"],
    ).astype(str)
    agg["recommended_action"] = agg.priority.map({
        "Routine": "Continue routine monitoring",
        "Monitor": "Review trend at next operations cycle",
        "High": "Assign regional engineering investigation",
        "Critical": "Escalate for urgent human-led assessment",
    })
    return agg.sort_values(["priority_score", "site_id"], ascending=[False, True]).reset_index(drop=True)


def build_summary(priorities: pd.DataFrame) -> dict:
    counts = priorities.priority.value_counts().to_dict()
    return {
        "sites_assessed": int(len(priorities)),
        "priority_counts": {k: int(v) for k, v in counts.items()},
        "mean_priority_score": round(float(priorities.priority_score.mean()), 2),
        "highest_priority_sites": priorities.head(5)[
            ["site_id", "region", "priority_score", "priority", "recommended_action"]
        ].to_dict(orient="records"),
        "data_classification": "synthetic demonstration data",
        "decision_boundary": "Advisory prioritization only; no automated network action",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Optional canonical site/day CSV from Project 12")
    parser.add_argument("--sites", type=int, default=30)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=111)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    raw = pd.read_csv(args.input) if args.input else generate_dataset(args.sites, args.days, args.seed)
    priorities = prioritize_sites(raw)
    summary = build_summary(priorities)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    raw.to_csv(args.output_dir / "synthetic_assurance_observations.csv", index=False)
    priorities.to_csv(args.output_dir / "site_priority_queue.csv", index=False)
    (args.output_dir / "assurance_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(priorities.head(10).to_string(index=False))
    print(f"\nAssessed {summary['sites_assessed']} sites. Outputs: {args.output_dir}")


if __name__ == "__main__":
    main()
