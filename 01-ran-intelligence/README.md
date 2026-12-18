# 01 — RAN Intelligence & Performance Analytics

**Status: In progress — synthetic-data baseline committed; automated validation pending.**

## Objective
Build an explainable analytics and ML workflow for identifying underperforming cells/sites, understanding KPI patterns, and prioritizing engineering investigation.

## Current implementation
- Deterministic synthetic daily cell KPI generator.
- Input schema and KPI range validation.
- Cell-level KPI aggregation.
- Transparent rule-based risk score and Low/Medium/High triage categories.
- Unit tests for reproducibility, ranking, missing columns, and invalid KPI values.

**Important:** The risk score is a transparent heuristic, not a trained predictive model and not a vendor-specific optimization recommendation.

## Run locally

From the repository root:

```bash
pip install -r requirements.txt
cd 01-ran-intelligence
python generate_synthetic_data.py --days 60 --cells 20
python analyze_kpis.py
pytest -q
```

The generator writes `data/synthetic_ran_kpis.csv`; the analysis writes `outputs/ran_cell_priority.csv`. Both outputs are local artifacts and are not committed.

## KPI data contract
The sample schema contains date, cell_id, region, availability_pct, accessibility_pct, retainability_pct, dl_prb_utilization_pct, and avg_dl_throughput_mbps. Values are synthetic. Real vendor counters require mapping, unit validation, and documented aggregation rules.

## Next engineering steps
1. Run CI and correct any failing tests.
2. Add data dictionary, KPI trend plots, and region-level summaries.
3. Add temporal validation and compare interpretable ML baselines only if defensible target labels exist.
4. Document model limitations, false-alert behaviour, and operational review workflow.

## Data safeguards
Use synthetic or authorized aggregated data. Do not publish live site identifiers, coordinates, vendor credentials, or confidential network topology.
