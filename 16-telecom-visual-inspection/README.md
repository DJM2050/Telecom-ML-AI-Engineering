# 16 — Telecom Site, Tower & Antenna Visual Inspection

**Status: validated software prototype — synthetic vision pipeline and human-reviewed inspection record tests.**

A telecom-domain adaptation of the image-classification pipeline from [Mohammad Jasim Uddin's medical-image-classification-pytorch](https://github.com/mohammad-jasim-uddin/medical-image-classification-pytorch). The project demonstrates PyTorch CNN training, evaluation, inference, FastAPI, Streamlit and test automation.

## Scope and safety boundary

The baseline visual model classifies synthetic grayscale patterns into `clear_surface`, `obstruction_like`, and `corrosion_like`. The tower/antenna extension adds six synthetic geometric-pattern classes: panel antenna-like, microwave dish-like, feeder cable-like, mount hardware-like, corrosion-pattern-like and obstruction-pattern-like.

**These are synthetic visual-pattern labels, not verified equipment conditions or defect detections.** No real tower, antenna, feeder, connector, mount, grounding or lightning-protection photographs are included. The models have not been trained or evaluated on field imagery. Do not use them to certify site readiness, determine climb safety, assess structural integrity, verify RF alignment or compliance, or make maintenance decisions.

## Implemented

- Deterministic synthetic grayscale datasets and PyTorch CNNs.
- Training/evaluation pipeline and macro precision, recall, F1 and accuracy.
- Model state and metadata persistence.
- Pillow-based baseline inference.
- FastAPI upload endpoint and Streamlit demonstration UI.
- Tower/antenna synthetic pattern training script.
- Human-reviewed inspection-record schema with timezone, taxonomy, severity and disposition validation.
- Explicit human-review gate and no automated work-order flag.
- Automated tests for data, model, training, inference and tower inspection records.

## Install and run

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m pip install -r 16-telecom-visual-inspection/requirements-vision.txt
cd 16-telecom-visual-inspection
python scripts/train.py --epochs 2 --samples 180
python scripts/train_tower.py --epochs 3 --samples 240
pytest -q
uvicorn app.api:app --host 127.0.0.1 --port 8000
streamlit run app/streamlit_app.py
```

The training scripts write model weights and metadata to `models/`, which is ignored by Git.

## API

- `GET /health`
- `POST /predict` with multipart image field `file`

The API limits uploads to 8 MiB, checks image content, and returns class probabilities for the baseline synthetic-pattern model. Production use requires authentication, authorization, TLS, rate limits, malware scanning, image retention controls and approved data governance.

## Validation

Tests validate code paths, schema rules and synthetic data mechanics only. No real-world visual accuracy, defect-detection sensitivity, field readiness or operational benefit is claimed. A credible evaluation requires an authorized representative image corpus, site/asset-level group splits, independent field labels, class-imbalance analysis, calibration, false-negative review and external field validation.

See [Tower and Antenna Inspection Extension](TOWER_ANTENNA_INSPECTION.md) for the taxonomy, training command, human review contract and field validation plan.

## Upstream attribution

Adapted from **Medical Image Classification — PyTorch CNN**, by Mohammad Jasim Uddin: https://github.com/mohammad-jasim-uddin/medical-image-classification-pytorch. The upstream repository is MIT licensed. Copyright and license terms are preserved in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Portfolio integration

Project 08 can provide authorized runbook context after a human reviews a visual finding. Project 09 governs any follow-on operational proposal. Project 13 remains the portfolio's governed read-only application layer. This project has no automatic network or work-order write path.
