import pytest
torch = pytest.importorskip("torch")
from telecom_vision.model import TelecomSurfaceCNN


def test_forward_shape():
    model = TelecomSurfaceCNN(num_classes=3)
    assert model(torch.randn(4, 1, 64, 64)).shape == (4, 3)
