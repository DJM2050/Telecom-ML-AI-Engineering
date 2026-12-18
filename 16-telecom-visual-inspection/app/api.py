import sys
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from telecom_vision.inference import load_model, predict_bytes

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
app = FastAPI(title="Telecom Visual Inspection API", version="0.1.0")
_model = None


def get_model():
    global _model
    if _model is None:
        _model = load_model()
    return _model


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": _model is not None}


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(415, detail="Only JPEG, PNG and WebP images are accepted")
    payload = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, detail="Image exceeds 8 MiB upload limit")
    try:
        return predict_bytes(payload, get_model())
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(400, detail=str(exc)) from exc
