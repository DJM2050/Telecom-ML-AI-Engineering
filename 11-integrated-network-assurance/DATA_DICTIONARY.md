# Data Dictionary

The pipeline creates one synthetic record per site per day. Values are generated from a fixed random seed for reproducibility.

| Column | Type | Unit / definition | Validation |
|---|---|---|---|
| date | string | ISO date | non-null |
| site_id | string | synthetic site key | non-null |
| region | string | synthetic region | non-null |
| availability_pct | float | availability percentage | 0-100 |
| accessibility_pct | float | accessibility percentage | 0-100 |
| retainability_pct | float | retainability percentage | 0-100 |
| prb_utilization_pct | float | resource utilization percentage | 0-100 |
| latency_ms | float | latency in milliseconds | >=0 |
| packet_loss_pct | float | packet loss percentage | 0-10 for generated sample |
| energy_kwh_day | float | daily site energy in kWh | >=0 |
| open_critical_alarms | integer | open critical alarm count | >=0 |
| open_tickets | integer | open ticket count | >=0 |

The dictionary describes this prototype only. Real integrations must preserve source timestamps, vendor and technology context, measurement intervals, units, provenance, and missing-data semantics.
