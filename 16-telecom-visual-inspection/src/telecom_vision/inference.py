from __future__ import annotations
import io
from pathlib import Path
import numpy as np
import torch
from PIL import Image, UnidentifiedImageError
from .config import CLASS_NAMES, IMAGE_SIZE, MODEL_PATH
from .model import TelecomSurfaceCNN


def load_model(path=MODEL_PATH):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Model weights not found: {path}. Run scripts/train.py first.")
    model = TelecomSurfaceCNN(len(CLASS_NAMES))
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    model.eval()
    return model


def image_to_tensor(image: Image.Image):
    if not isinstance(image, Image.Image):
        raise TypeError("Expected a Pillow Image")
    array = np.asarray(image.convert("L").resize((IMAGE_SIZE, IMAGE_SIZE)), dtype=np.float32) / 255.0
    return torch.from_numpy(array).unsqueeze(0).unsqueeze(0)


def predict_pil(image: Image.Image, model=None):
    model = model or load_model()
    with torch.no_grad():
        probabilities = torch.softmax(model(image_to_tensor(image)), dim=1)[0]
    index = int(probabilities.argmax())
    return {"prediction": CLASS_NAMES[index], "confidence": float(probabilities[index]),
            "probabilities": {name: float(prob) for name, prob in zip(CLASS_NAMES, probabilities.tolist())},
            "decision_boundary": "synthetic visual-pattern classification; human review required"}


def predict_bytes(data: bytes, model=None):
    if not data:
        raise ValueError("Image payload is empty")
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            return predict_pil(image.copy(), model)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Payload is not a valid supported image") from exc
