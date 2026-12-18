from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "telecom_cnn.pt"
META_PATH = MODEL_DIR / "metadata.json"
IMAGE_SIZE = 64
CLASS_NAMES = ["clear_surface", "obstruction_like", "corrosion_like"]
