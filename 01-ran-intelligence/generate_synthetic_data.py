"""Generate deterministic synthetic daily RAN cell KPI observations."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def generate_data(days: int = 60, cells: int = 20, seed: int = 42) -> pd.DataFrame:
    if days < 2 or cells < 1:
        raise ValueError("days must be >= 2 and cells must be >= 1")
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-01-01", periods=days, freq="D")
    rows = []
    regions = ["North", "South", "East", "West", "Central"]
    for i in range(cells):
        cell_id = f"CELL-{i + 1:03d}"
        region = regions[i % len(regions)]
        baseline = rng.uniform(65, 88)
        for day_index, day in enumerate(dates):
            degradation = 0.0
            if i % 7 == 0 and day_index >= days * 0.65:
                degradation = min(24.0, (day_index - days * 0.65) * 1.2)
            utilization = np.clip(baseline + 8 * np.sin(day_index / 7) + rng.normal(0, 4) + degradation, 5, 100)
            availability = np.clip(99.5 - degradation * 0.09 + rng.normal(0, 0.12), 90, 100)
            accessibility = np.clip(99.0 - degradation * 0.12 + rng.normal(0, 0.25), 85, 100)
            retainability = np.clip(99.2 - degradation * 0.10 + rng.normal(0, 0.2), 85, 100)
            throughput = np.clip(75 - utilization * 0.48 + rng.normal(0, 3) - degradation * 0.35, 1, 100)
            rows.append({
                "date": day.date().isoformat(),
                "cell_id": cell_id,
                "region": region,
                "availability_pct": round(float(availability), 3),
                "accessibility_pct": round(float(accessibility), 3),
                "retainability_pct": round(float(retainability), 3),
                "dl_prb_utilization_pct": round(float(utilization), 3),
                "avg_dl_throughput_mbps": round(float(throughput), 3),
            })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=60)
    parser.add_argument("--cells", type=int, default=20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("data/synthetic_ran_kpis.csv"))
    args = parser.parse_args()
    frame = generate_data(args.days, args.cells, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"Wrote {len(frame):,} rows to {args.output}")


if __name__ == "__main__":
    main()
