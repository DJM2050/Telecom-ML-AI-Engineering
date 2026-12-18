# 03 — Telecom Traffic Forecasting

**Status: Planned**

## Objective
Forecast network traffic and utilization to support capacity planning and congestion-risk assessment.

## Scope
- Define hourly/daily traffic series and calendar features.
- Establish naive seasonal and statistical baselines before advanced models.
- Compare forecasting horizons and error by site/region/technology segment.
- Estimate capacity threshold breach risk and uncertainty.
- Document retraining and drift checks.

## Planned deliverables
Synthetic time-series generator, baseline forecasting notebook, model comparison, backtesting report, and capacity-planning outputs.

## Validation criteria
Rolling-origin backtesting, leakage-safe features, MAE/RMSE/sMAPE as appropriate, prediction intervals where supported, and clear limits on extrapolation.
