import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import torch
from torch import nn
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from telecom_vision.model import TelecomSurfaceCNN
from telecom_vision.tower_data import TOWER_CLASS_NAMES, create_tower_loaders

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train synthetic tower/antenna pattern CNN")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--samples", type=int, default=240)
    parser.add_argument("--seed", type=int, default=73)
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("--epochs must be positive")
    torch.manual_seed(args.seed)
    train_loader, val_loader = create_tower_loaders(n_samples=args.samples, seed=args.seed)
    model = TelecomSurfaceCNN(num_classes=len(TOWER_CLASS_NAMES))
    optimizer, criterion = torch.optim.Adam(model.parameters(), lr=1e-3), nn.CrossEntropyLoss()
    for _ in range(args.epochs):
        model.train()
        for images, labels in train_loader:
            optimizer.zero_grad()
            loss = criterion(model(images), labels)
            loss.backward()
            optimizer.step()
    model.eval()
    actual, predicted = [], []
    with torch.no_grad():
        for images, labels in val_loader:
            predicted.extend(model(images).argmax(1).tolist())
            actual.extend(labels.tolist())
    p, r, f1, _ = precision_recall_fscore_support(actual, predicted, average="macro", zero_division=0)
    metrics = {"accuracy": float(accuracy_score(actual, predicted)), "precision_macro": float(p),
               "recall_macro": float(r), "f1_macro": float(f1), "validation_samples": len(actual),
               "dataset_boundary": "synthetic geometric patterns only"}
    output = Path(__file__).resolve().parents[1] / "models"
    output.mkdir(exist_ok=True)
    torch.save(model.state_dict(), output / "tower_antenna_cnn.pt")
    (output / "tower_antenna_metadata.json").write_text(json.dumps({
        "class_names": TOWER_CLASS_NAMES, "seed": args.seed, "epochs": args.epochs,
        "metrics": metrics, "human_review_required": True,
    }, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
