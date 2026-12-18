from __future__ import annotations

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset, random_split


class SyntheticTelecomImageDataset(Dataset):
    """Deterministic synthetic patterns; not photographs or defect ground truth."""

    def __init__(self, n_samples: int = 180, image_size: int = 64, seed: int = 42):
        if n_samples < 3:
            raise ValueError("n_samples must be at least 3")
        if image_size < 16:
            raise ValueError("image_size must be at least 16")
        self.n_samples, self.image_size, self.seed = n_samples, image_size, seed

    def __len__(self):
        return self.n_samples

    def __getitem__(self, idx):
        if idx < 0 or idx >= self.n_samples:
            raise IndexError(idx)
        rng = np.random.default_rng(self.seed + idx)
        label = idx % 3
        h = w = self.image_size
        yy, xx = np.mgrid[:h, :w]
        image = rng.normal(0.12, 0.025, (h, w)).astype(np.float32)
        if label == 0:
            image += 0.15 * np.exp(-((xx-w/2)**2 + (yy-h/2)**2) / (2*(h/3.5)**2))
        elif label == 1:
            image += 0.30 * np.exp(-((xx-w*.38)**2 + (yy-h*.50)**2) / (2*(h/7)**2))
            image += 0.26 * np.exp(-((xx-w*.63)**2 + (yy-h*.55)**2) / (2*(h/8)**2))
        else:
            cx, cy = rng.integers(w//4, 3*w//4), rng.integers(h//4, 3*h//4)
            image += 0.52 * np.exp(-((xx-cx)**2 + (yy-cy)**2) / (2*(h/16)**2))
        image = np.clip(image, 0.0, 1.0)
        return torch.from_numpy(image).unsqueeze(0), label


def create_loaders(batch_size=24, n_samples=180, seed=42):
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    dataset = SyntheticTelecomImageDataset(n_samples=n_samples, seed=seed)
    train_size = int(0.8 * len(dataset))
    generator = torch.Generator().manual_seed(seed)
    train_set, val_set = random_split(dataset, [train_size, len(dataset)-train_size], generator=generator)
    return (DataLoader(train_set, batch_size=batch_size, shuffle=True, generator=generator),
            DataLoader(val_set, batch_size=batch_size, shuffle=False))
