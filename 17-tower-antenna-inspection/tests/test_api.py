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


def test_photo_quality_endpoint_reports_usability_not_condition():
    from io import BytesIO
    from PIL import Image

    buffer = BytesIO()
    Image.new("RGB", (640, 480), (120, 120, 120)).save(buffer, format="PNG")
    response = client.post("/photo-quality",
                           files={"file": ("tower.png", buffer.getvalue(), "image/png")})
    assert response.status_code == 200
    payload = response.json()
    assert payload["quality_status"] == "review_required"
    assert "low_contrast" in payload["flags"]


def test_photo_quality_endpoint_rejects_non_image_mime():
    response = client.post("/photo-quality",
                           files={"file": ("notes.txt", b"not an image", "text/plain")})
    assert response.status_code == 415


def test_photo_quality_endpoint_rejects_invalid_image_bytes():
    response = client.post("/photo-quality",
                           files={"file": ("broken.png", b"not an image", "image/png")})
    assert response.status_code == 422
