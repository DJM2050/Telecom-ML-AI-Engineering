import logging
import json
import pytest
import pandas as pd
from fastapi.testclient import TestClient
from app.main import create_app, csv_safe, build_site_operational_readiness, build_inspection_site_summary, load_site_inspection_reports

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("TELECOM_API_KEYS",
        "viewer-test-token:viewer,analyst-test-token:analyst,admin-test-token:admin")
    return TestClient(create_app())

def test_health_is_public_and_reports_service(client):
    response = client.get("/health", headers={"X-Request-ID":"trace-123"})
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers.get("X-Request-ID") == "trace-123"

def test_assurance_summary_requires_bearer_token(client):
    assert client.get("/api/v1/assurance/summary").status_code == 401

def test_viewer_can_read_assurance_and_quality(client):
    headers = {"Authorization":"Bearer viewer-test-token"}
    summary = client.get("/api/v1/assurance/summary", headers=headers)
    queue = client.get("/api/v1/assurance/priority-queue", headers=headers)
    quality = client.get("/api/v1/data-quality", headers=headers)
    assert summary.status_code == queue.status_code == quality.status_code == 200
    assert summary.json()["sites_assessed"] == 2
    assert len(queue.json()) == 2
    assert quality.json()["complete_source_rows"] == 2

def test_priority_filter_rejects_unknown_values(client):
    response = client.get("/api/v1/assurance/priority-queue?priority=emergency",
        headers={"Authorization":"Bearer viewer-test-token"})
    assert response.status_code == 400

def test_viewer_cannot_download_powerbi_export(client):
    response = client.get("/api/v1/powerbi/site-priority.csv",
        headers={"Authorization":"Bearer viewer-test-token"})
    assert response.status_code == 403

def test_analyst_can_download_powerbi_export(client):
    response = client.get("/api/v1/powerbi/site-priority.csv",
        headers={"Authorization":"Bearer analyst-test-token"})
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "site_id,region,observations,priority_score" in response.text

def test_missing_auth_configuration_fails_closed(monkeypatch):
    monkeypatch.delenv("TELECOM_API_KEYS", raising=False)
    response = TestClient(create_app()).get("/api/v1/assurance/summary",
        headers={"Authorization":"Bearer any-token"})
    assert response.status_code == 503

@pytest.mark.parametrize("invalid_config", [
    "viewer-token:viewer,malformed-entry",
    "same-token:viewer,same-token:admin",
    "unknown-role-token:root",
    "token with spaces:viewer",
])
def test_malformed_duplicate_or_unsupported_credentials_fail_closed(monkeypatch, invalid_config):
    monkeypatch.setenv("TELECOM_API_KEYS", invalid_config)
    response = TestClient(create_app()).get("/api/v1/assurance/summary",
        headers={"Authorization":"Bearer any-token"})
    assert response.status_code == 503

def test_invalid_token_is_rejected(client):
    response = client.get("/api/v1/assurance/summary",
        headers={"Authorization":"Bearer wrong-token"})
    assert response.status_code == 401

def test_admin_can_read_and_export(client):
    headers = {"Authorization":"Bearer admin-test-token"}
    assert client.get("/api/v1/assurance/summary", headers=headers).status_code == 200
    assert client.get("/api/v1/powerbi/site-priority.csv", headers=headers).status_code == 200

def test_audit_log_excludes_bearer_secret(client, caplog):
    caplog.set_level(logging.INFO, logger="telecom_platform")
    secret = "viewer-test-token"
    client.get("/api/v1/assurance/summary", headers={"Authorization":f"Bearer {secret}"})
    assert secret not in caplog.text
    assert '"event":"http_access"' in caplog.text

def test_invalid_request_id_is_replaced(client):
    response = client.get("/health", headers={"X-Request-ID":"x" * 65})
    request_id = response.headers["X-Request-ID"]
    assert request_id != "x" * 65
    assert len(request_id) == 36

def test_csv_safe_handles_formula_whitespace_and_control_prefixes():
    unsafe = ["=1+1", "  =1+1", "\n=1+1", "\t+1", "@SUM(A1:A2)", "-1"]
    assert all(csv_safe(value).startswith("'") for value in unsafe)
    assert csv_safe("ordinary text") == "ordinary text"
    assert csv_safe(-1) == -1

def test_csv_export_escapes_formula_payloads(client):
    app = create_app()
    app.state.demo_state["queue"].loc[0, "recommended_action"] = " =HYPERLINK('https://example.invalid','open')"
    response = TestClient(app).get("/api/v1/powerbi/site-priority.csv",
        headers={"Authorization":"Bearer analyst-test-token"})
    assert response.status_code == 200
    assert "' =HYPERLINK" in response.text

def test_inventory_api_exposes_item_position_and_site_readiness(client):
    headers = {"Authorization":"Bearer viewer-test-token"}
    inventory = client.get("/api/v1/inventory/reconciliation", headers=headers)
    readiness = client.get("/api/v1/inventory/site-readiness", headers=headers)
    quality = client.get("/api/v1/inventory/data-quality", headers=headers)
    assert inventory.status_code == readiness.status_code == quality.status_code == 200
    assert len(inventory.json()) == 3
    assert len(readiness.json()) == 2
    site_two = next(row for row in readiness.json() if row["site_id"] == "SITE-002")
    assert site_two["readiness_pct"] == pytest.approx(71.43, abs=.01)
    assert quality.json()["item_codes_reconciled"] == 3

def test_viewer_cannot_download_inventory_powerbi_export(client):
    response = client.get("/api/v1/powerbi/inventory-position.csv",
        headers={"Authorization":"Bearer viewer-test-token"})
    assert response.status_code == 403

def test_analyst_can_download_inventory_and_site_readiness_exports(client):
    headers = {"Authorization":"Bearer analyst-test-token"}
    inventory = client.get("/api/v1/powerbi/inventory-position.csv", headers=headers)
    readiness = client.get("/api/v1/powerbi/site-readiness.csv", headers=headers)
    assert inventory.status_code == readiness.status_code == 200
    assert "item_code,ordered_qty,delivered_qty" in inventory.text
    assert "site_id,nominal_site_id,required_qty" in readiness.text

def test_site_operational_readiness_combines_exact_site_keys(client):
    headers = {"Authorization":"Bearer viewer-test-token"}
    response = client.get("/api/v1/sites/operational-readiness", headers=headers)
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    assert all(row["integration_status"] == "matched" for row in rows)
    assert {row["site_id"] for row in rows} == {"SITE-1", "SITE-2"}
    assert all(row["assurance_site_id"].startswith("SITE-000") for row in rows)
    assert all(row["inventory_site_id"].startswith("SITE-00") for row in rows)
    assert all(row["network_assurance_status"] == "assessed" for row in rows)
    assert {row["inventory_readiness_status"] for row in rows} <= {"ready", "gaps"}
    site_two = next(row for row in rows if row["site_id"] == "SITE-2")
    assert site_two["readiness_pct"] == pytest.approx(71.43, abs=.01)
    assert site_two["priority"] in {"Routine", "Monitor", "High", "Critical"}

def test_site_operational_readiness_export_is_analyst_only(client):
    viewer = client.get("/api/v1/powerbi/site-operational-readiness.csv",
        headers={"Authorization":"Bearer viewer-test-token"})
    analyst = client.get("/api/v1/powerbi/site-operational-readiness.csv",
        headers={"Authorization":"Bearer analyst-test-token"})
    assert viewer.status_code == 403
    assert analyst.status_code == 200
    assert "integration_status" in analyst.text.splitlines()[0]

def test_site_operational_readiness_rejects_ambiguous_site_mapping(client):
    app = create_app()
    app.state.demo_state["inventory"]["site_readiness"] = pd.concat([
        app.state.demo_state["inventory"]["site_readiness"],
        app.state.demo_state["inventory"]["site_readiness"].iloc[[0]],
    ], ignore_index=True)
    response = TestClient(app).get("/api/v1/sites/operational-readiness",
        headers={"Authorization":"Bearer viewer-test-token"})
    assert response.status_code == 409

def test_site_operational_readiness_preserves_unmatched_sites(client):
    app = create_app()
    app.state.demo_state["inventory"]["site_readiness"].loc[0, "site_id"] = "SITE-999"
    response = TestClient(app).get("/api/v1/sites/operational-readiness",
        headers={"Authorization":"Bearer viewer-test-token"})
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 3
    assert {row["integration_status"] for row in rows} == {
        "matched", "missing_inventory_mapping", "missing_network_assurance"
    }

def test_site_operational_readiness_rejects_canonical_key_collisions(client):
    app = create_app()
    app.state.demo_state["queue"].loc[1, "site_id"] = "SITE-00001"
    response = TestClient(app).get("/api/v1/sites/operational-readiness",
        headers={"Authorization":"Bearer viewer-test-token"})
    assert response.status_code == 409


def test_ran_advisories_endpoint_is_authenticated_and_advisory_only(client):
    assert client.get("/api/v1/ran/advisories").status_code == 401
    response = client.get("/api/v1/ran/advisories",
        headers={"Authorization": "Bearer viewer-test-token"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["execution_boundary"] == "advisory_only_no_network_write_path"
    assert payload["data_classification"] == "synthetic demonstration data"
    assert len(payload["advisory_candidates"]) == 3
    assert all(item["status"] == "advisory" for item in payload["advisory_candidates"])
    assert all(item["approval_required"] is True for item in payload["advisory_candidates"])


def test_site_operational_readiness_includes_ai_ran_forecast_context(client):
    response = client.get("/api/v1/sites/operational-readiness",
        headers={"Authorization": "Bearer viewer-test-token"})
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    for row in rows:
        assert row["forecast_integration_status"] == "matched"
        assert row["forecast_cell_count"] == 1
        assert 0 <= row["forecast_max_prb_pct"] <= 100
        assert row["forecast_threshold_pct"] == 80
        assert row["forecast_approval_required"] is True
        assert row["forecast_execution_enabled"] is False
        assert row["forecast_model_family"] == "Ridge"
        assert row["forecast_data_classification"] == "synthetic demonstration data"


def test_site_operational_readiness_rejects_forecast_site_id_collisions(client):
    app = create_app()
    collision = dict(app.state.demo_state["rapp_advisories"][0])
    collision["site_id"] = "SITE-1"
    collision["cell_id"] = "CELL-COLLISION"
    collision["candidate_id"] = "advisory-collision"
    app.state.demo_state["rapp_advisories"].append(collision)
    response = TestClient(app).get("/api/v1/sites/operational-readiness",
        headers={"Authorization": "Bearer viewer-test-token"})
    assert response.status_code == 409


def test_inspection_site_summary_endpoint_requires_auth_and_exposes_human_review(client):
    assert client.get("/api/v1/inspections/site-summary").status_code == 401
    response = client.get("/api/v1/inspections/site-summary",
        headers={"Authorization": "Bearer viewer-test-token"})
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    site_one = next(row for row in rows if row["site_id"] == "SITE-1")
    assert site_one["inspection_high_observation_count"] == 1
    assert site_one["inspection_critical_observation_count"] == 0
    assert site_one["inspection_workflow_status"] == "human_review_required"
    assert site_one["inspection_review_required"] is True
    assert site_one["inspection_execution_enabled"] is False
    assert len(site_one["inspection_evidence_sha256"]) == 64
    assert site_one["inspection_data_classification"] == "synthetic demonstration data"
    assert "evidence_note" not in site_one


def test_site_operational_readiness_includes_tower_inspection_context(client):
    response = client.get("/api/v1/sites/operational-readiness",
        headers={"Authorization": "Bearer viewer-test-token"})
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    site_one = next(row for row in rows if row["site_id"] == "SITE-1")
    site_two = next(row for row in rows if row["site_id"] == "SITE-2")
    assert site_one["inspection_integration_status"] == "matched"
    assert site_one["inspection_high_observation_count"] == 1
    assert site_one["inspection_review_required"] is True
    assert site_one["inspection_execution_enabled"] is False
    assert site_two["inspection_medium_observation_count"] == 1
    assert all(row["inspection_workflow_status"] == "human_review_required" for row in rows)


def test_inspection_site_summary_rejects_canonical_site_id_collisions(client):
    records = client.app.state.demo_state["inspection_reports"]
    collision = dict(records[0])
    collision["site_id"] = "SITE-1"
    collision["inspection_id"] = "SYNTH-COLLISION"
    with pytest.raises(ValueError, match="colliding site identifiers"):
        build_inspection_site_summary(
            records + [collision], "synthetic demonstration data"
        )


def test_inspection_loader_rejects_unknown_project17_finding(client, tmp_path):
    record = {key: value for key, value in client.app.state.demo_state["inspection_reports"][0].items() if not key.startswith("_")}
    record["inspection_id"] = "SYNTH-INVALID-FINDING"
    record["observations"] = [dict(record["observations"][0])]
    record["observations"][0]["finding"] = "unknown_finding"
    feed = {
        "schema_version": "1.0",
        "source_project": "17-tower-antenna-inspection",
        "data_classification": "synthetic demonstration data",
        "records": [record],
    }
    path = tmp_path / "invalid-inspection-feed.json"
    path.write_text(json.dumps(feed), encoding="utf-8")
    with pytest.raises(ValueError, match="Project 17 schema"):
        load_site_inspection_reports(path)
