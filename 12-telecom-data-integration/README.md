# 12. Telecom Data Integration & Reconciliation

A source-adapter prototype that consolidates independent RAN, transport, energy, and operations CSV feeds into a canonical site/day dataset.

## Capabilities

- Validates source-specific schemas, dates, join keys, numeric types, KPI ranges, and count fields.
- Rejects duplicate site/day keys within a feed rather than silently double-counting.
- Uses an outer join so unmatched records from any domain remain visible.
- Adds source-presence flags and a source-count field.
- Reports feed record counts, source coverage, complete/partial rows, and null measurement counts.
- Does not impute missing measurements.

## Input contracts

| Feed | Required fields |
|---|---|
| RAN | date, site_id, region, availability_pct, accessibility_pct, retainability_pct, prb_utilization_pct |
| Transport | date, site_id, latency_ms, packet_loss_pct |
| Energy | date, site_id, energy_kwh_day |
| Operations | date, site_id, open_critical_alarms, open_tickets |

All feeds use a normalized calendar date and a site identifier. Real adapters must reconcile source-specific site IDs, timezone and sampling-window differences, counter semantics, units, and provenance before joining.

## Run

From the repository root, install the shared requirements and run:

\`\`\`bash
pip install -r requirements.txt
python 12-telecom-data-integration/source_reconciliation.py --ran path/to/ran.csv --transport path/to/transport.csv --energy path/to/energy.csv --operations path/to/operations.csv
python -m pytest 12-telecom-data-integration -q
\`\`\`

Any subset of the four source arguments can be supplied. Outputs default to the current working directory's outputs folder; override with --output-dir.

## Outputs

- canonical_site_day.csv — reconciled site/day table with domain source flags.
- data_quality_report.json — source coverage, partial records, and missing measurement counts.

## Limitations and controls

This is a CSV-based integration prototype, not a live OSS/BSS connector or streaming ingestion service. It has no vendor-specific API adapters, schema registry, identity mapping service, scheduling, secrets management, or production observability. Use synthetic, public, or explicitly authorized and sanitized data. Missingness is intentionally preserved for downstream policy decisions; do not treat a partial record as a healthy site.


## End-to-end sample

From the repository root, run the bundled sample feeds through reconciliation and then Project 11:

```bash
python 12-telecom-data-integration/source_reconciliation.py --ran 12-telecom-data-integration/sample_data/ran.csv --transport 12-telecom-data-integration/sample_data/transport.csv --energy 12-telecom-data-integration/sample_data/energy.csv --operations 12-telecom-data-integration/sample_data/operations.csv --output-dir outputs
python 11-integrated-network-assurance/assurance_pipeline.py --input outputs/canonical_site_day.csv --output-dir outputs/assurance
```

The integration test exercises this handoff in-process. Project 11 rejects rows with missing required measurements, so inspect the reconciliation report and resolve source gaps before scoring.
