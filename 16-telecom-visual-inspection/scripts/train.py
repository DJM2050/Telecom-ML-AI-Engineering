import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from telecom_vision.training import train

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train synthetic telecom visual-pattern CNN")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--samples", type=int, default=180)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    _, metrics = train(epochs=args.epochs, n_samples=args.samples, seed=args.seed)
    print("Synthetic visual-pattern training complete")
    for key, value in metrics.items():
        print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
