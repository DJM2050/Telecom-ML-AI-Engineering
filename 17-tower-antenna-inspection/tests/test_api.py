from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_health_is_liveness_only():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_model_status_never_claims_a_generic_fallback(monkeypatch):
    import app.api as api
    monkeypatch.setattr(api, "_detector", None)
    monkeypatch.setattr(api, "_detector_checked", True)
    response = client.get("/model/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False


def test_inspect_rejects_unsupported_mime():
    response = client.post("/inspect", data={"asset_id": "SITE-1"},
                           files={"file": ("x.txt", b"not an image", "text/plain")})
    assert response.status_code == 415
