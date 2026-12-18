import pytest
from PIL import Image
torch = pytest.importorskip("torch")
from telecom_vision.inference import image_to_tensor, predict_bytes
from telecom_vision.model import TelecomSurfaceCNN


def test_image_tensor_shape():
    assert image_to_tensor(Image.new("RGB", (32, 48))).shape == (1, 1, 64, 64)


def test_invalid_image_is_rejected():
    with pytest.raises(ValueError):
        predict_bytes(b"not-an-image", TelecomSurfaceCNN())
