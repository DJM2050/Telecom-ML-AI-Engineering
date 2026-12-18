# 11. Integrated Network Assurance

A reproducible, synthetic-data pipeline that consolidates RAN quality, transport performance, site energy, and operations workload into an explainable site-priority queue.

## What it does

1. Generates deterministic daily site-level observations.
2. Validates required fields, nulls, ranges, and non-negative operational measures.
3. Aggregates observations by site and region.
4. Calculates separate RAN, transport, operations, and energy risk components.
5. Applies explicit illustrative weights to produce a 0-100 advisory priority score.
6. Exports source observations, a ranked queue, and a JSON management summary.

## Run

From the repository root:

```bash
pip install -r requirements.txt
python 11-integrated-network-assurance/assurance_pipeline.py --sites 30 --days 30 --seed 111
python -m pytest 11-integrated-network-assurance -q
```

Outputs are written to `11-integrated-network-assurance/outputs/` by default when run from this directory. To choose another destination, pass `--output-dir`.

## Data contract

| Field | Unit / meaning |
|---|---|
| date | ISO calendar date |
| site_id, region | Synthetic site and region keys |
| availability_pct, accessibility_pct, retainability_pct | Percentage, 0-100 |
| prb_utilization_pct | RAN resource utilization, 0-100 |
| latency_ms | Milliseconds |
| packet_loss_pct | Percentage, 0-10 in this demonstration |
| energy_kwh_day | Daily site energy, kWh |
| open_critical_alarms, open_tickets | Non-negative counts |

## Scoring model

The final score combines RAN (40%), transport (25%), operations (25%), and energy (10%). Each component is normalized to a 0-100 scale using transparent rule-based transformations. These weights and thresholds are demonstration policy parameters, not operator-approved SLAs or vendor-counter definitions.

Priority bands: Routine (below 20), Monitor (20-40), High (40-60), Critical (60+).

## Limitations and controls

- All generated records are synthetic; no operator data is included.
- This is a deterministic rule-based prioritization baseline, not a trained predictive model.
- Correlation, causality, business impact, and model calibration have not been established.
- Vendor-specific KPI definitions, sampling windows, topology, and alarm taxonomies require adapter-specific validation.
- The queue is advisory. It does not create tickets, change configuration, or execute network actions.
- Before operational use, validate with authorized data, engineering owners, agreed thresholds, temporal/site-aware testing, and a controlled pilot.
