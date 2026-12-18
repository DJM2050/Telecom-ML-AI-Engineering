"""Synthetic tower/antenna visual-pattern dataset. Not field photographs or defect labels."""
from __future__ import annotations

import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader, random_split

TOWER_CLASS_NAMES = (
    "panel_antenna_like",
    "microwave_dish_like",
    "feeder_cable_like",
    "mount_hardware_like",
    "corrosion_pattern_like",
    "obstruction_pattern_like",
)


class SyntheticTowerAntennaDataset(Dataset):
    """Six deterministic geometric patterns for pipeline testing only."""

    def __init__(self, n_samples: int = 240, image_size: int = 64, seed: int = 73):
        if n_samples < len(TOWER_CLASS_NAMES):
            raise ValueError(f"n_samples must be at least {len(TOWER_CLASS_NAMES)}")
        if image_size < 24:
            raise ValueError("image_size must be at least 24")
        self.n_samples, self.image_size, self.seed = n_samples, image_size, seed

    def __len__(self):
        return self.n_samples

    def __getitem__(self, idx):
        if idx < 0 or idx >= self.n_samples:
            raise IndexError(idx)
        rng = np.random.default_rng(self.seed + idx)
        label = idx % len(TOWER_CLASS_NAMES)
        h = w = self.image_size
        yy, xx = np.mgrid[:h, :w]
        image = rng.normal(0.08, 0.018, (h, w)).astype(np.float32)
        if label == 0:  # panel-like vertical rectangular silhouette
            image[h//5:4*h//5, w//3:2*w//3] += 0.55
            image[h//4:h//4+2, w//4:3*w//4] += 0.25
        elif label == 1:  # dish-like ring and feed arm
            radius = np.sqrt((xx-w/2)**2 + (yy-h/2)**2)
            image[np.abs(radius-h/4) < 2.0] += 0.65
            image[h//2-1:h//2+2, w//2:4*w//5] += 0.35
        elif label == 2:  # parallel cable-like lines
            for offset in (-7, 0, 7):
                image[:, w//2+offset:w//2+offset+2] += 0.55
        elif label == 3:  # bracket / mount-like horizontal and vertical members
            image[h//4:h//4+3, w//5:4*w//5] += 0.6
            image[h//4:3*h//4, w//2-2:w//2+2] += 0.6
            image[3*h//4-3:3*h//4, w//3:2*w//3] += 0.6
        elif label == 4:  # scattered irregular corrosion-like patches
            for _ in range(12):
                cx, cy = rng.integers(5, w-5), rng.integers(5, h-5)
                image += 0.5 * np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*rng.uniform(2, 5)**2))
        else:  # obstruction-like blob crossing a structural line
            image[:, w//2-1:w//2+2] += 0.35
            cx, cy = rng.integers(w//3, 2*w//3), rng.integers(h//3, 2*h//3)
            image += 0.55 * np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*(h/9)**2))
        image = np.clip(image, 0.0, 1.0)
        return torch.from_numpy(image).unsqueeze(0), label


def create_tower_loaders(batch_size=24, n_samples=240, seed=73):
    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    dataset = SyntheticTowerAntennaDataset(n_samples=n_samples, seed=seed)
    train_size = int(0.8 * len(dataset))
    generator = torch.Generator().manual_seed(seed)
    train_set, val_set = random_split(dataset, [train_size, len(dataset)-train_size], generator=generator)
    return (DataLoader(train_set, batch_size=batch_size, shuffle=True, generator=generator),
            DataLoader(val_set, batch_size=batch_size, shuffle=False))
