"""Reconcile telecom procurement, warehouse stock, deployed assets and site BOMs."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import pandas as pd

SOURCE_COLUMNS = {
    "purchase_orders": ["po_id", "po_date", "item_code", "ordered_qty", "delivered_qty", "unit_cost_usd"],
    "warehouse_stock": ["snapshot_date", "warehouse_id", "item_code", "on_hand_qty", "reserved_qty", "unit_cost_usd"],
    "site_deployment": ["snapshot_date", "site_id", "nominal_site_id", "item_code", "deployed_qty"],
    "site_bom": ["snapshot_date", "site_id", "nominal_site_id", "item_code", "required_qty"],
}
SNAPSHOT_SOURCES = ("warehouse_stock", "site_deployment", "site_bom")


def _read(path: str | Path, source: str) -> pd.DataFrame:
    if source not in SOURCE_COLUMNS:
        raise ValueError(f"Unsupported inventory source: {source}")
    frame = pd.read_csv(path)
    missing = sorted(set(SOURCE_COLUMNS[source]).difference(frame.columns))
    if missing:
        raise ValueError(f"{source} feed missing columns: {missing}")
    frame = frame[SOURCE_COLUMNS[source]].copy()
    if frame["item_code"].isna().any():
        raise ValueError(f"{source} contains null item_code values")
    if source == "purchase_orders":
        if frame["po_id"].isna().any():
            raise ValueError("purchase_orders contains null po_id values")
        frame["po_id"] = frame["po_id"].astype(str).str.strip()
        frame["po_date"] = pd.to_datetime(frame["po_date"], errors="coerce")
        if frame["po_date"].isna().any():
            raise ValueError("purchase_orders contains invalid or missing po_date values")
        if (frame["po_id"] == "").any():
            raise ValueError("purchase_orders contains blank po_id")
        if frame.duplicated(["po_id", "item_code"]).any():
            raise ValueError("purchase_orders contains duplicate PO/item lines")
    else:
        dates = pd.to_datetime(frame["snapshot_date"], errors="coerce")
        if dates.isna().any():
            raise ValueError(f"{source} contains invalid or missing snapshot_date values")
        frame["snapshot_date"] = dates.dt.strftime("%Y-%m-%d")
        if frame["snapshot_date"].nunique() != 1:
            raise ValueError(f"{source} must contain exactly one reporting snapshot date")
    frame["item_code"] = frame["item_code"].astype(str).str.strip().str.upper()
    if (frame["item_code"] == "").any():
        raise ValueError(f"{source} contains blank item_code")
    if source == "warehouse_stock":
        if frame["warehouse_id"].isna().any():
            raise ValueError("warehouse_stock contains null warehouse_id values")
        frame["warehouse_id"] = frame["warehouse_id"].astype(str).str.strip()
        if (frame["warehouse_id"] == "").any():
            raise ValueError("warehouse_stock contains blank warehouse_id")
        key = ["snapshot_date", "warehouse_id", "item_code"]
        qty = ["on_hand_qty", "reserved_qty", "unit_cost_usd"]
    elif source == "site_deployment":
        if frame[["site_id", "nominal_site_id"]].isna().any().any():
            raise ValueError(f"{source} contains null site identifiers")
        frame["site_id"] = frame["site_id"].astype(str).str.strip()
        frame["nominal_site_id"] = frame["nominal_site_id"].astype(str).str.strip()
        if (frame[["site_id", "nominal_site_id"]] == "").any().any():
            raise ValueError("site_deployment contains blank site identifiers")
        key = ["snapshot_date", "site_id", "nominal_site_id", "item_code"]
        qty = ["deployed_qty"]
    elif source == "site_bom":
        frame["site_id"] = frame["site_id"].astype(str).str.strip()
        frame["nominal_site_id"] = frame["nominal_site_id"].astype(str).str.strip()
        if (frame[["site_id", "nominal_site_id"]] == "").any().any():
            raise ValueError("site_bom contains blank site identifiers")
        key = ["snapshot_date", "site_id", "nominal_site_id", "item_code"]
        qty = ["required_qty"]
    else:
        qty = ["ordered_qty", "delivered_qty", "unit_cost_usd"]
    for col in qty:
        frame[col] = pd.to_numeric(frame[col], errors="raise")
        if frame[col].isna().any() or (frame[col] < 0).any():
            raise ValueError(f"{source}.{col} must contain non-negative numeric values")
    if source == "purchase_orders":
        if (frame["unit_cost_usd"] <= 0).any():
            raise ValueError("purchase_orders.unit_cost_usd must be greater than zero")
        if (frame["delivered_qty"] > frame["ordered_qty"]).any():
            raise ValueError("delivered_qty cannot exceed ordered_qty")
    if source == "warehouse_stock":
        if (frame["unit_cost_usd"] <= 0).any():
            raise ValueError("warehouse_stock.unit_cost_usd must be greater than zero")
        if (frame["reserved_qty"] > frame["on_hand_qty"]).any():
            raise ValueError("reserved_qty cannot exceed on_hand_qty")
    if source in ("site_deployment", "site_bom"):
        col = "deployed_qty" if source == "site_deployment" else "required_qty"
        if (frame[col] % 1 != 0).any():
            raise ValueError(f"{source}.{col} must contain whole-unit quantities")
    if source != "purchase_orders" and frame.duplicated(key).any():
        raise ValueError(f"{source} contains duplicate reporting keys")
    return frame


def reconcile_inventory(source_paths: dict[str, str | Path]) -> dict:
    """Return item-level stock/procurement position and site-level BOM readiness."""
    if set(source_paths) != set(SOURCE_COLUMNS):
        missing = sorted(set(SOURCE_COLUMNS).difference(source_paths))
        extra = sorted(set(source_paths).difference(SOURCE_COLUMNS))
        raise ValueError(f"Provide all four sources; missing={missing}, unsupported={extra}")
    frames = {name: _read(path, name) for name, path in source_paths.items()}
    snapshot_dates = {frames[name]["snapshot_date"].iloc[0] for name in SNAPSHOT_SOURCES}
    if len(snapshot_dates) != 1:
        raise ValueError("warehouse, deployment and BOM feeds must share one snapshot date")
    mapping = pd.concat([
        frames["site_deployment"][["site_id", "nominal_site_id"]],
        frames["site_bom"][["site_id", "nominal_site_id"]],
    ]).drop_duplicates()
    if mapping.groupby("nominal_site_id")["site_id"].nunique().gt(1).any():
        raise ValueError("nominal_site_id maps to multiple site_id values")

    po = frames["purchase_orders"].copy()
    po["ordered_value_usd"] = po["ordered_qty"] * po["unit_cost_usd"]
    po["open_order_qty"] = po["ordered_qty"] - po["delivered_qty"]
    po["open_order_value_usd"] = po["open_order_qty"] * po["unit_cost_usd"]
    po_agg = po.groupby("item_code", as_index=False).agg(
        ordered_qty=("ordered_qty", "sum"),
        delivered_qty=("delivered_qty", "sum"),
        open_order_qty=("open_order_qty", "sum"),
        ordered_value_usd=("ordered_value_usd", "sum"),
        open_order_value_usd=("open_order_value_usd", "sum"),
    )
    po_agg["po_weighted_unit_cost_usd"] = (
        po_agg["ordered_value_usd"] / po_agg["ordered_qty"].replace(0, pd.NA)
    )

    stock = frames["warehouse_stock"].copy()
    stock["on_hand_value_usd"] = stock["on_hand_qty"] * stock["unit_cost_usd"]
    stock_agg = stock.groupby("item_code", as_index=False).agg(
        on_hand_qty=("on_hand_qty", "sum"),
        reserved_qty=("reserved_qty", "sum"),
        on_hand_value_usd=("on_hand_value_usd", "sum"),
    )
    deployment = frames["site_deployment"].groupby("item_code", as_index=False).agg(
        deployed_qty=("deployed_qty", "sum")
    )
    items = po_agg.merge(stock_agg, on="item_code", how="outer", validate="one_to_one")
    items = items.merge(deployment, on="item_code", how="outer", validate="one_to_one")
    qty_cols = ["ordered_qty", "delivered_qty", "open_order_qty", "ordered_value_usd",
                "open_order_value_usd", "on_hand_qty", "reserved_qty", "on_hand_value_usd", "deployed_qty"]
    items[qty_cols] = items[qty_cols].fillna(0)
    items["available_qty"] = items["on_hand_qty"] - items["reserved_qty"]
    items["current_position_qty"] = items["on_hand_qty"] + items["deployed_qty"]
    items["delivered_not_in_current_position_qty"] = items["delivered_qty"] - items["current_position_qty"]
    items["weighted_unit_cost_usd"] = items["po_weighted_unit_cost_usd"]
    items["estimated_inventory_position_value_usd"] = (
        items["on_hand_value_usd"] + items["deployed_qty"] * items["weighted_unit_cost_usd"].fillna(0)
    )
    items = items.drop(columns=["po_weighted_unit_cost_usd"]).sort_values("item_code").reset_index(drop=True)

    bom = frames["site_bom"].groupby(
        ["site_id", "nominal_site_id", "item_code"], as_index=False
    )["required_qty"].sum()
    deployed = frames["site_deployment"].groupby(
        ["site_id", "nominal_site_id", "item_code"], as_index=False
    )["deployed_qty"].sum()
    site_items = bom.merge(deployed, on=["site_id", "nominal_site_id", "item_code"],
                           how="outer", validate="one_to_one")
    site_items[["required_qty", "deployed_qty"]] = site_items[["required_qty", "deployed_qty"]].fillna(0)
    site_items["shortfall_qty"] = (site_items["required_qty"] - site_items["deployed_qty"]).clip(lower=0)
    site_items["excess_qty"] = (site_items["deployed_qty"] - site_items["required_qty"]).clip(lower=0)
    site_items["item_readiness_pct"] = (
        site_items["deployed_qty"] / site_items["required_qty"].replace(0, pd.NA) * 100
    ).clip(upper=100)
    readiness = site_items.groupby(["site_id", "nominal_site_id"], as_index=False).agg(
        required_qty=("required_qty", "sum"),
        deployed_qty=("deployed_qty", "sum"),
        shortfall_qty=("shortfall_qty", "sum"),
        excess_qty=("excess_qty", "sum"),
        required_item_lines=("required_qty", lambda x: int((x > 0).sum())),
        fully_ready_item_lines=("item_readiness_pct", lambda x: int((x >= 100).sum())),
    )
    readiness["readiness_pct"] = (
        readiness["deployed_qty"] / readiness["required_qty"].replace(0, pd.NA) * 100
    ).clip(upper=100).round(2)
    items = items.round(2)
    site_items = site_items.round(2)
    readiness = readiness.round(2)
    report = {
        "snapshot_date": next(iter(snapshot_dates)),
        "source_record_counts": {name: int(len(frame)) for name, frame in frames.items()},
        "item_codes_reconciled": int(len(items)),
        "sites_assessed": int(len(readiness)),
        "site_bom_lines": int(len(site_items)),
        "unmatched_deployment_lines": int((site_items["required_qty"] == 0).sum()),
        "join_policy": "exact normalized item_code and site identifiers; no fuzzy matching",
        "quantity_policy": "all quantities expressed in source units; unit conversions are not inferred",
        "data_classification": "source-provided; verify authorization and sensitivity before use",
    }
    summary = {
        "snapshot_date": report["snapshot_date"],
        "item_codes_reconciled": int(len(items)),
        "sites_assessed": int(len(readiness)),
        "ordered_qty": round(float(items["ordered_qty"].sum()), 2),
        "delivered_qty": round(float(items["delivered_qty"].sum()), 2),
        "open_order_qty": round(float(items["open_order_qty"].sum()), 2),
        "available_warehouse_qty": round(float(items["available_qty"].sum()), 2),
        "deployed_qty": round(float(items["deployed_qty"].sum()), 2),
        "mean_site_readiness_pct": round(float(readiness["readiness_pct"].mean()), 2),
        "decision_boundary": "Inventory and readiness reconciliation only; no procurement or network action",
    }
    return {"items": items, "site_items": site_items, "site_readiness": readiness,
            "quality": report, "summary": summary}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for source in SOURCE_COLUMNS:
        parser.add_argument(f"--{source.replace('_', '-')}", required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    paths = {name: getattr(args, name) for name in SOURCE_COLUMNS}
    result = reconcile_inventory(paths)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    result["items"].to_csv(args.output_dir / "item_reconciliation.csv", index=False)
    result["site_items"].to_csv(args.output_dir / "site_bom_reconciliation.csv", index=False)
    result["site_readiness"].to_csv(args.output_dir / "site_readiness.csv", index=False)
    (args.output_dir / "inventory_summary.json").write_text(
        json.dumps({"summary": result["summary"], "data_quality": result["quality"]}, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
