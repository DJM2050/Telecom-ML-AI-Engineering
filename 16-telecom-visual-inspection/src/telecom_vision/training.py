from __future__ import annotations

import json
from pathlib import Path
import torch
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from torch import nn
from .config import CLASS_NAMES, IMAGE_SIZE, META_PATH, MODEL_PATH
from .data import create_loaders
from .model import TelecomSurfaceCNN


def evaluate(model, loader, device):
    model.eval()
    actual, predicted, total_loss = [], [], 0.0
    criterion = nn.CrossEntropyLoss()
    with torch.no_grad():
        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            logits = model(images)
            total_loss += criterion(logits, labels).item() * len(labels)
            predicted.extend(logits.argmax(1).cpu().tolist())
            actual.extend(labels.cpu().tolist())
    precision, recall, f1, _ = precision_recall_fscore_support(actual, predicted, average="macro", zero_division=0)
    return {"loss": total_loss/len(loader.dataset), "accuracy": float(accuracy_score(actual, predicted)),
            "precision_macro": float(precision), "recall_macro": float(recall), "f1_macro": float(f1)}


def train(epochs=2, batch_size=24, n_samples=180, learning_rate=1e-3, seed=42,
          model_path=MODEL_PATH, metadata_path=META_PATH):
    if epochs < 1:
        raise ValueError("epochs must be positive")
    torch.manual_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    train_loader, val_loader = create_loaders(batch_size, n_samples, seed)
    model = TelecomSurfaceCNN(len(CLASS_NAMES)).to(device)
    optimizer, criterion, history = torch.optim.Adam(model.parameters(), lr=learning_rate), nn.CrossEntropyLoss(), []
    for epoch in range(epochs):
        model.train()
        cumulative_loss = 0.0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            loss = criterion(model(images), labels)
            loss.backward()
            optimizer.step()
            cumulative_loss += loss.item() * len(labels)
        metrics = evaluate(model, val_loader, device)
        metrics.update({"train_loss": cumulative_loss/len(train_loader.dataset), "epoch": epoch+1})
        history.append(metrics)
    model_path, metadata_path = Path(model_path), Path(metadata_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.cpu().state_dict(), model_path)
    metadata_path.write_text(json.dumps({"class_names": CLASS_NAMES, "image_size": IMAGE_SIZE,
        "seed": seed, "dataset": "deterministic synthetic visual patterns", "history": history}, indent=2), encoding="utf-8")
    return model.cpu(), history[-1]
