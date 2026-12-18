from pathlib import Path
import pandas as pd
import pytest
from inventory_reconciliation import reconcile_inventory, _read

def write_csv(tmp_path: Path, name: str, rows: list[dict]) -> Path:
    path = tmp_path / f"{name}.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path

def sample_paths(tmp_path):
    return {
        "purchase_orders": write_csv(tmp_path, "po", [
            {"po_id":"PO-1","po_date":"2026-07-01","item_code":"BBU-5900","ordered_qty":10,"delivered_qty":8,"unit_cost_usd":12000},
            {"po_id":"PO-2","po_date":"2026-07-03","item_code":"RRU-5501","ordered_qty":20,"delivered_qty":18,"unit_cost_usd":2200},
            {"po_id":"PO-3","po_date":"2026-07-05","item_code":"ASIB-01","ordered_qty":10,"delivered_qty":10,"unit_cost_usd":450},
        ]),
        "warehouse_stock": write_csv(tmp_path, "stock", [
            {"snapshot_date":"2026-10-01","warehouse_id":"WH-ADD-01","item_code":"BBU-5900","on_hand_qty":2,"reserved_qty":1,"unit_cost_usd":12000},
            {"snapshot_date":"2026-10-01","warehouse_id":"WH-ADD-01","item_code":"RRU-5501","on_hand_qty":6,"reserved_qty":2,"unit_cost_usd":2200},
            {"snapshot_date":"2026-10-01","warehouse_id":"WH-ADD-01","item_code":"ASIB-01","on_hand_qty":3,"reserved_qty":0,"unit_cost_usd":450},
        ]),
        "site_deployment": write_csv(tmp_path, "deployment", [
            {"snapshot_date":"2026-10-01","site_id":"SITE-001","nominal_site_id":"NS-001","item_code":"BBU-5900","deployed_qty":2},
            {"snapshot_date":"2026-10-01","site_id":"SITE-001","nominal_site_id":"NS-001","item_code":"RRU-5501","deployed_qty":4},
            {"snapshot_date":"2026-10-01","site_id":"SITE-001","nominal_site_id":"NS-001","item_code":"ASIB-01","deployed_qty":2},
            {"snapshot_date":"2026-10-01","site_id":"SITE-002","nominal_site_id":"NS-002","item_code":"BBU-5900","deployed_qty":1},
            {"snapshot_date":"2026-10-01","site_id":"SITE-002","nominal_site_id":"NS-002","item_code":"RRU-5501","deployed_qty":3},
            {"snapshot_date":"2026-10-01","site_id":"SITE-002","nominal_site_id":"NS-002","item_code":"ASIB-01","deployed_qty":1},
        ]),
        "site_bom": write_csv(tmp_path, "bom", [
            {"snapshot_date":"2026-10-01","site_id":"SITE-001","nominal_site_id":"NS-001","item_code":"BBU-5900","required_qty":2},
            {"snapshot_date":"2026-10-01","site_id":"SITE-001","nominal_site_id":"NS-001","item_code":"RRU-5501","required_qty":4},
            {"snapshot_date":"2026-10-01","site_id":"SITE-001","nominal_site_id":"NS-001","item_code":"ASIB-01","required_qty":2},
            {"snapshot_date":"2026-10-01","site_id":"SITE-002","nominal_site_id":"NS-002","item_code":"BBU-5900","required_qty":1},
            {"snapshot_date":"2026-10-01","site_id":"SITE-002","nominal_site_id":"NS-002","item_code":"RRU-5501","required_qty":4},
            {"snapshot_date":"2026-10-01","site_id":"SITE-002","nominal_site_id":"NS-002","item_code":"ASIB-01","required_qty":2},
        ]),
    }

def test_item_reconciliation_calculates_po_stock_and_deployment(tmp_path):
    result = reconcile_inventory(sample_paths(tmp_path))
    bbu = result["items"].set_index("item_code").loc["BBU-5900"]
    assert bbu.ordered_qty == 10
    assert bbu.delivered_qty == 8
    assert bbu.open_order_qty == 2
    assert bbu.on_hand_qty == 2
    assert bbu.deployed_qty == 3
    assert bbu.current_position_qty == 5
    assert bbu.delivered_not_in_current_position_qty == 3

def test_available_stock_excludes_reserved_quantity(tmp_path):
    result = reconcile_inventory(sample_paths(tmp_path))
    rru = result["items"].set_index("item_code").loc["RRU-5501"]
    assert rru.on_hand_qty == 6
    assert rru.reserved_qty == 2
    assert rru.available_qty == 4

def test_site_readiness_is_bom_weighted_and_capped(tmp_path):
    result = reconcile_inventory(sample_paths(tmp_path))
    sites = result["site_readiness"].set_index("site_id")
    assert sites.loc["SITE-001", "readiness_pct"] == 100
    assert sites.loc["SITE-002", "readiness_pct"] == pytest.approx(71.43, abs=.01)
    assert sites.loc["SITE-002", "shortfall_qty"] == 2

def test_unplanned_deployment_is_preserved_as_an_exception(tmp_path):
    paths = sample_paths(tmp_path)
    extra = pd.read_csv(paths["site_deployment"])
    extra.loc[len(extra)] = ["2026-10-01","SITE-001","NS-001","EXTRA-ITEM",1]
    extra.to_csv(paths["site_deployment"], index=False)
    result = reconcile_inventory(paths)
    assert result["quality"]["unmatched_deployment_lines"] == 1
    assert "EXTRA-ITEM" in set(result["site_items"].item_code)

def test_po_delivery_cannot_exceed_ordered_quantity(tmp_path):
    paths = sample_paths(tmp_path)
    po = pd.read_csv(paths["purchase_orders"])
    po.loc[0, "delivered_qty"] = 11
    po.to_csv(paths["purchase_orders"], index=False)
    with pytest.raises(ValueError, match="cannot exceed"):
        reconcile_inventory(paths)

def test_reserved_stock_cannot_exceed_on_hand(tmp_path):
    paths = sample_paths(tmp_path)
    stock = pd.read_csv(paths["warehouse_stock"])
    stock.loc[0, "reserved_qty"] = 3
    stock.to_csv(paths["warehouse_stock"], index=False)
    with pytest.raises(ValueError, match="reserved_qty cannot exceed"):
        reconcile_inventory(paths)

def test_negative_deployed_quantity_is_rejected(tmp_path):
    paths = sample_paths(tmp_path)
    deployment = pd.read_csv(paths["site_deployment"])
    deployment.loc[0, "deployed_qty"] = -1
    deployment.to_csv(paths["site_deployment"], index=False)
    with pytest.raises(ValueError, match="non-negative"):
        reconcile_inventory(paths)

def test_duplicate_purchase_order_item_line_is_rejected(tmp_path):
    paths = sample_paths(tmp_path)
    po = pd.read_csv(paths["purchase_orders"])
    po = pd.concat([po, po.iloc[[0]]], ignore_index=True)
    po.to_csv(paths["purchase_orders"], index=False)
    with pytest.raises(ValueError, match="duplicate PO/item"):
        reconcile_inventory(paths)

def test_mismatched_snapshot_dates_are_rejected(tmp_path):
    paths = sample_paths(tmp_path)
    stock = pd.read_csv(paths["warehouse_stock"])
    stock.loc[0, "snapshot_date"] = "2026-10-02"
    stock.to_csv(paths["warehouse_stock"], index=False)
    with pytest.raises(ValueError, match="exactly one reporting snapshot date"):
        reconcile_inventory(paths)

def test_conflicting_nominal_site_mapping_is_rejected(tmp_path):
    paths = sample_paths(tmp_path)
    deployment = pd.read_csv(paths["site_deployment"])
    deployment.loc[0, "site_id"] = "SITE-OTHER"
    deployment.to_csv(paths["site_deployment"], index=False)
    with pytest.raises(ValueError, match="maps to multiple"):
        reconcile_inventory(paths)

def test_missing_required_columns_are_rejected(tmp_path):
    bad = write_csv(tmp_path, "bad_po", [{"po_id":"PO-1","item_code":"BBU-5900"}])
    paths = sample_paths(tmp_path)
    paths["purchase_orders"] = bad
    with pytest.raises(ValueError, match="missing columns"):
        reconcile_inventory(paths)
