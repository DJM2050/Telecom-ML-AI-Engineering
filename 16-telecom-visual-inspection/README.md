# 16 — Telecom Site & Equipment Visual Inspection

**Status: implementation branch; PyTorch CPU CI validation pending.**

A telecom-domain adaptation of the image-classification pipeline from [Mohammad Jasim Uddin's medical-image-classification-pytorch](https://github.com/mohammad-jasim-uddin/medical-image-classification-pytorch). The upstream MIT-licensed project demonstrates a PyTorch CNN, synthetic image data, training/validation, inference, FastAPI, Streamlit, Docker and tests. This project retains the reusable engineering pattern while replacing clinical labels with telecom surface-pattern classes.

## Scope and safety boundary

This prototype classifies synthetic grayscale patterns into `clear_surface`, `obstruction_like`, and `corrosion_like`. These are **synthetic visual-pattern labels**, not verified equipment conditions. The generated images are not photographs of telecom sites, and the model has not been trained or evaluated on real tower, antenna, cabinet, feeder, shelter, battery, or power-system imagery. Do not use it to certify site readiness, raise field work orders automatically, assess structural safety, or make maintenance decisions.

## Implemented

- Deterministic synthetic image dataset.
- Compact PyTorch CNN with training/evaluation loops.
- Accuracy, macro precision, macro recall and macro F1.
- Model state and metadata persistence.
- Single-image inference from Pillow images.
- FastAPI upload endpoint and Streamlit demonstration UI.
- Unit tests for data, model, training and inference.

## Install and run

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m pip install -r 16-telecom-visual-inspection/requirements-vision.txt
cd 16-telecom-visual-inspection
python scripts/train.py --epochs 2 --samples 180
pytest -q
uvicorn app.api:app --host 127.0.0.1 --port 8000
streamlit run app/streamlit_app.py
```

The first training run writes model weights and metadata to `models/`, which is ignored by Git.

## API

- `GET /health`
- `POST /predict` with multipart image field `file`

The API limits uploads to 8 MiB, checks image content, and returns class probabilities. Production use requires authentication, authorization, TLS, rate limits, malware scanning, image retention controls, and approved data governance.

## Validation

Tests validate code paths and synthetic data mechanics only. No real-world visual accuracy, defect-detection sensitivity, field readiness, or operational benefit is claimed. A credible evaluation requires an authorized representative image corpus, site/equipment-level group splits, independent field labels, class-imbalance analysis, calibration, false-negative review, and external field validation.

## Upstream attribution

Adapted from **Medical Image Classification — PyTorch CNN**, by Mohammad Jasim Uddin: https://github.com/mohammad-jasim-uddin/medical-image-classification-pytorch. The upstream repository is MIT licensed. Copyright and license terms are preserved in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The telecom adaptation changes the domain, labels, safety boundary and integration intent.

## Portfolio integration

Project 08 can provide authorized runbook context after a human reviews a visual finding. Project 09 governs any follow-on operational proposal. Project 13 remains the portfolio's governed read-only application layer. This project has no automatic network or work-order write path.
