from fastapi import FastAPI, File, HTTPException, UploadFile
from tower_inspection.quality import assess_image

app = FastAPI(title="Tower & Antenna Inspection Evidence API", version="0.1.0")
MAX_BYTES = 8 * 1024 * 1024

@app.get("/health")
def health():
    return {"status": "ok", "service": "tower-antenna-inspection-evidence"}

@app.post("/v1/photo-quality")
async def photo_quality(file: UploadFile = File(...)):
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=415, detail="JPEG, PNG, or WEBP required")
    payload = await file.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 8 MiB limit")
    try:
        report = assess_image(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return report.to_dict()
