import pytest
pytest.importorskip("torch")
from telecom_vision.training import train


def test_training_smoke(tmp_path):
    model, metrics = train(epochs=1, n_samples=60, batch_size=12,
        model_path=tmp_path / "model.pt", metadata_path=tmp_path / "metadata.json")
    assert 0 <= metrics["accuracy"] <= 1
    assert metrics["loss"] >= 0
    assert (tmp_path / "model.pt").is_file()
    assert (tmp_path / "metadata.json").is_file()
    assert model.training is False
