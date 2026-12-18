# 01 — RAN Intelligence & Performance Analytics

**Status: Planned**

## Objective
Build an explainable analytics and ML workflow for identifying underperforming cells/sites, understanding KPI patterns, and prioritizing engineering investigation.

## Scope
- Define a vendor-neutral KPI data contract with explicit counter names, units, aggregation windows, and missing-data rules.
- Explore availability, accessibility, retainability, mobility, utilization, and throughput indicators.
- Segment cells/sites by performance patterns and identify persistent degradation.
- Develop baseline risk scoring or classification only when labelled outcomes are available.
- Produce prioritized, explainable recommendations for engineering review.

## Planned deliverables
Data dictionary, synthetic dataset generator, quality checks, exploratory notebook, baseline model (if justified), evaluation report, and dashboard-ready outputs.

## Validation criteria
Reproducible pipeline; tested KPI calculations; temporal and site-aware validation where appropriate; documented false-positive behaviour and limitations.

## Data safeguards
Use synthetic or authorized aggregated data. Do not publish live site identifiers, coordinates, vendor credentials, or confidential network topology.
