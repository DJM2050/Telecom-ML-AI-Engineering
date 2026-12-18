# 02 — Network Fault Prediction & Root-Cause Support

**Status: Planned**

## Objective
Prioritize network alarms and support fault investigation by correlating events with topology context, maintenance history, and service impact.

## Scope
- Normalize alarm/event schemas and timestamps.
- Deduplicate alarm storms and build event windows.
- Explore supervised fault classification when reliable incident labels exist.
- Develop explainable prioritization and candidate root-cause hypotheses.
- Measure alert precision, recall, lead time, and investigation usefulness.

## Planned deliverables
Synthetic alarm/event generator, data contracts, correlation baseline, model evaluation, and triage interface/API.

## Validation criteria
No temporal leakage; incident-level train/test separation; traceable evidence behind each suggested cause; human validation before operational action.
