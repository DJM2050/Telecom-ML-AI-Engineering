import pytest
torch = pytest.importorskip("torch")
from telecom_vision.data import SyntheticTelecomImageDataset, create_loaders


def test_dataset_shape_and_labels():
    dataset = SyntheticTelecomImageDataset(n_samples=9, image_size=64)
    image, label = dataset[0]
    assert image.shape == (1, 64, 64)
    assert label in (0, 1, 2)


def test_loaders_have_expected_split_sizes():
    train_loader, val_loader = create_loaders(batch_size=8, n_samples=30, seed=7)
    assert len(train_loader.dataset) == 24
    assert len(val_loader.dataset) == 6


def test_invalid_dataset_arguments():
    with pytest.raises(ValueError):
        SyntheticTelecomImageDataset(n_samples=2)
