# 14. Telecom Inventory, Procurement & Site Readiness

Synthetic-data reconciliation of purchase orders, warehouse stock, deployed equipment and site bills of materials (BOMs).

## Capabilities

- PO ordered, delivered and open quantities; ordered and open-order value.
- Warehouse on-hand, reserved and available stock by item code.
- Deployed quantities and current on-hand-plus-deployed position.
- Delivered quantity not represented in current stock/deployment position, surfaced as a reconciliation delta rather than assumed loss or consumption.
- Site BOM readiness, item shortfalls, unplanned deployment lines and excess quantities.
- Reporting-snapshot alignment, duplicate-key detection and source validation.
- Power BI-ready item and site datasets.

## Input contracts

| Source | Required columns |
|---|---|
| purchase_orders.csv | po_id, po_date, item_code, ordered_qty, delivered_qty, unit_cost_usd |
| warehouse_stock.csv | snapshot_date, warehouse_id, item_code, on_hand_qty, reserved_qty, unit_cost_usd |
| site_deployment.csv | snapshot_date, site_id, nominal_site_id, item_code, deployed_qty |
| site_bom.csv | snapshot_date, site_id, nominal_site_id, item_code, required_qty |

All snapshot feeds must use the same reporting date. Item codes are normalized to uppercase and matched exactly. Fuzzy matching is intentionally excluded: vendor aliases and model-code crosswalks must be reviewed and approved before reconciliation. Quantities remain in source units; no implicit unit conversion is performed. Values are USD in this demonstration contract.

## Run

From the repository root:

\`\`\`bash
python 14-telecom-inventory-analytics/inventory_reconciliation.py --purchase-orders 14-telecom-inventory-analytics/sample_data/purchase_orders.csv --warehouse-stock 14-telecom-inventory-analytics/sample_data/warehouse_stock.csv --site-deployment 14-telecom-inventory-analytics/sample_data/site_deployment.csv --site-bom 14-telecom-inventory-analytics/sample_data/site_bom.csv --output-dir outputs/inventory
python -m pytest 14-telecom-inventory-analytics -q
\`\`\`

## Outputs

- item_reconciliation.csv
- site_bom_reconciliation.csv
- site_readiness.csv
- inventory_summary.json

## Controls and limitations

This is a batch CSV prototype, not a Nokia/other-vendor API integration or ERP/warehouse connector. It does not infer model-code equivalence, serial-number traceability, site acceptance, or goods-receipt evidence. A delivered-versus-current-position delta is a reconciliation signal, not proof of loss. Validate source cut-off dates, PO lifecycle semantics, unit of measure, currency, returns, transfers, reservations and deployment status before using real extracts. Use synthetic or explicitly authorized and sanitized data only.


## API and Power BI integration

Project 13 exposes the reconciled item position at /api/v1/inventory/reconciliation and site BOM readiness at /api/v1/inventory/site-readiness. Analyst and admin roles can export /api/v1/powerbi/inventory-position.csv and /api/v1/powerbi/site-readiness.csv. The API reads the same four input contracts described above; it does not mutate procurement, stock or network systems. The combined 14-project test and container pipeline passed in [workflow run 50248407175](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50248407175).
