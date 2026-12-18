import logging
import pytest
from fastapi.testclient import TestClient
from app.main import create_app

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("TELECOM_API_KEYS",
        "viewer-test-token:viewer,analyst-test-token:analyst,admin-test-token:admin")
    return TestClient(create_app())

def test_health_is_public_and_reports_service(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers.get("X-Request-ID")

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

def test_invalid_token_is_rejected(client):
    response = client.get("/api/v1/assurance/summary",
        headers={"Authorization":"Bearer wrong-token"})
    assert response.status_code == 401

def test_audit_log_excludes_bearer_secret(client, caplog):
    caplog.set_level(logging.INFO, logger="telecom_platform")
    secret = "viewer-test-token"
    client.get("/api/v1/assurance/summary", headers={"Authorization":f"Bearer {secret}"})
    assert secret not in caplog.text
    assert '"event":"http_access"' in caplog.text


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
