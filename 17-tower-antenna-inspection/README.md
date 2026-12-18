# 17 — Telecom Tower & Antenna Inspection

**Status: implementation in progress; no field-validated detector or tower-safety assessment is claimed.**

A telecom-focused visual-inspection workflow for drone, elevated-platform, and ground-captured images. It is designed to localize visible assets and defects, preserve image/frame evidence, prioritize human review, and produce traceable inspection records.

## Inspection scope

- Tower structures: lattice members, monopoles, bracing, joints, visible deformation and corrosion.
- Antenna systems: panel antennas, microwave dishes, mounts, brackets, radomes and visible orientation anomalies.
- RF and ancillary assets: feeder/jumper cables, connectors, remote radio units (RRUs), grounding/bonding conductors and cable supports.
- Visible defect candidates: corrosion, missing/loose fasteners, damaged members, cable damage, displaced mounts, obstruction and vegetation encroachment.

A visual model cannot verify torque, hidden cracks, internal corrosion, grounding continuity, RF performance, structural capacity, wind loading, or safe climbing conditions. Findings are **inspection candidates**, not engineering certifications. High-priority items require qualified field assessment and approved safety procedures.

## Architecture

1. Validate image type, dimensions, size and capture metadata.
2. Run an explicitly configured, locally supplied object-detection model (YOLO adapter is optional).
3. Normalize detections into a versioned schema with asset ID, image/frame reference, bounding box, confidence and model provenance.
4. Apply conservative review-priority rules; confidence is not treated as defect severity.
5. Export JSON/CSV evidence for human review and downstream governed workflows.

## Model and data policy

- No model weights or private datasets are bundled.
- The API does not silently download pretrained weights. Configure `TOWER_INSPECTION_MODEL_PATH` with a locally obtained, trusted model file.
- The optional Ultralytics adapter requires the operator to review the upstream model, code and weight licenses independently.
- Use authorized, representative images only. Avoid faces, vehicle plates, precise site coordinates and other unnecessary personal or sensitive data.
- Split datasets by site/tower and capture session, not random frames, to reduce leakage.
- Report per-class precision/recall, mAP at documented IoU thresholds, false-negative rate, calibration, performance by distance/viewpoint/weather, and site-held-out results.

## Install and run

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m pip install -r 17-tower-antenna-inspection/requirements-vision.txt
cd 17-tower-antenna-inspection
python -m pytest -q
TOWER_INSPECTION_MODEL_PATH=/absolute/path/to/trusted-best.pt uvicorn app.api:app --host 127.0.0.1 --port 8017
```

On Windows PowerShell, set the model path with:
```powershell
$env:TOWER_INSPECTION_MODEL_PATH = "C:\\models\\trusted-best.pt"
uvicorn app.api:app --host 127.0.0.1 --port 8017
```

## API

- `GET /health` — service liveness only.
- `GET /model/status` — reports whether a local model is configured.
- `POST /inspect` — multipart image field `file`; optional `asset_id` and `capture_reference` form fields.

The endpoint rejects unsupported image types and oversized uploads. Production deployment additionally requires authentication, authorization, TLS, rate limiting, malware scanning, audit logging, controlled image retention, and a documented privacy impact assessment.

## Human review and priority

The triage layer labels detections for review; it does not declare an asset safe or unsafe. A high-priority flag means expedited inspection by a competent telecom/site engineer is recommended. Low-confidence or unknown classes remain reviewable and are never silently treated as clear.

## Upstream engineering references

- [Cell tower antenna detector](https://github.com/sarahsaju/cell-tower-antenna-detector) — Apache-2.0 repository; useful YOLO training/inference and frame-level bounding-box export pattern. Its repository contains a narrow antenna detector, not a complete telecom tower condition-assessment system. Model/data provenance must be independently checked.
- [AI Tower Faults Detection / Nova Grid](https://github.com/Amogha-D-Ankola/AI_Tower_Faults_Detection) — useful public architecture reference for inspection history, report generation, triage and UI. No repository license was identified during review; no source code was copied.
- [AI-Powered Telecom Tower Inspection Drone](https://github.com/zulqarnain345/AI-Powered-Telecom-Tower-Inspection-Drone) — project description is relevant, but the repository was empty at review time; no implementation was imported.

## Validation boundary

Automated tests cover schema validation, geometry, triage, report serialization and API safety. They do not measure detector accuracy. Before field use, obtain licensed tower/antenna imagery with independent labels, define an inspection taxonomy with telecom structural/RF SMEs, run site-held-out evaluation, and complete field acceptance and safety reviews.
