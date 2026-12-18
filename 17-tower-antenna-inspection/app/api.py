from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tower_inspection.detector import configured_detector
from tower_inspection.reporting import build_inspection_record
from tower_inspection.quality import assess_image

MAX_UPLOAD_BYTES = 12 * 1024 * 1024
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp"}
app = FastAPI(title="Telecom Tower & Antenna Inspection API", version="0.1.0")
_detector = None
_detector_checked = False


def get_detector():
    global _detector, _detector_checked
    if not _detector_checked:
        _detector = configured_detector()
        _detector_checked = True
    return _detector


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model/status")
def model_status():
    detector = get_detector()
    return {"configured": detector is not None,
            "model": "local YOLO weights" if detector else None,
            "note": "No generic or downloaded fallback model is used."}


@app.post("/inspect")
async def inspect(
    file: UploadFile = File(...),
    asset_id: str = Form(...),
    capture_reference: str | None = Form(default=None),
):
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(415, "Only JPEG, PNG and WebP images are accepted")
    payload = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image exceeds 12 MiB upload limit")
    if not asset_id.strip() or len(asset_id) > 128:
        raise HTTPException(422, "asset_id is required and limited to 128 characters")
    detector = get_detector()
    if detector is None:
        raise HTTPException(503, "No trusted local model configured; set TOWER_INSPECTION_MODEL_PATH")
    suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[file.content_type]
    try:
        with Image.open(__import__("io").BytesIO(payload)) as image:
            image.verify()
        with Image.open(__import__("io").BytesIO(payload)) as image:
            width, height = image.size
            if width < 64 or height < 64 or width * height > 40_000_000:
                raise HTTPException(422, "Image dimensions are outside supported limits")
        with tempfile.NamedTemporaryFile(suffix=suffix) as tmp:
            tmp.write(payload)
            tmp.flush()
            detections = detector.predict(tmp.name)
        return build_inspection_record(detections, width, height,
                                       asset_id=asset_id.strip(),
                                       capture_reference=capture_reference)
    except UnidentifiedImageError as exc:
        raise HTTPException(400, "Invalid image content") from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc



@app.post("/photo-quality")
async def photo_quality(file: UploadFile = File(...)):
    """Assess whether an image is usable for human review; never assess asset condition."""
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(415, "Only JPEG, PNG and WebP images are accepted")
    payload = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image exceeds 12 MiB upload limit")
    try:
        return assess_image(payload, max_pixels=40_000_000).to_dict()
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
