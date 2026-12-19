# 17 — Telecom Tower & Antenna Inspection

**Status: validated software prototype — 33/33 Project 17 tests passed in CI run 207. No field-validated detector or tower-safety assessment is claimed.**

A telecom-focused visual-inspection workflow for drone, elevated-platform and ground-captured images. It combines optional local object detection, conservative human-review triage, image-usability checks, structured reviewer observations and evidence-bound JSON/CSV records.

## Inspection scope

- **Tower structures:** lattice members, monopoles, bracing, joints, visible deformation and corrosion.
- **Antenna systems:** panel antennas, microwave dishes, mounts, brackets, radomes and visible orientation anomalies.
- **RF and ancillary assets:** feeder/jumper cables, connectors, remote radio units (RRUs), grounding/bonding conductors and cable supports.
- **Visible defect candidates:** corrosion, missing/loose fasteners, damaged members, cable damage, displaced mounts, obstruction and vegetation encroachment.

A visual model cannot verify torque, hidden cracks, internal corrosion, grounding continuity, RF performance, structural capacity, wind loading or safe climbing conditions. Findings are **inspection candidates**, not engineering certifications.

## Delivered components

1. **Image intake and quality gate** — JPEG/PNG/WEBP validation, size and pixel limits, resolution, luminance and contrast flags. This measures evidence usability only.
2. **Optional local YOLO adapter** — loads only a trusted local weights file explicitly configured with `TOWER_INSPECTION_MODEL_PATH`. It does not download fallback weights.
3. **Typed detection contract** — approved asset/finding taxonomy, confidence range and image-bounded bounding-box validation.
4. **Conservative triage** — expedited/planned/routine/uncertain human-review queues. Confidence is not severity and no result declares an asset safe.
5. **Human observation checklist** — tower structure, antenna/mount, feeders/connectors and visible site-safety context, with reviewer, photo reference, evidence note and severity.
6. **Evidence reporting** — versioned JSON records and CSV export with spreadsheet formula-prefix neutralization.
7. **FastAPI service** — health, model status, photo-quality and inspection endpoints.

## Install and run

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m pip install -r 17-tower-antenna-inspection/requirements-vision.txt
cd 17-tower-antenna-inspection
python -m pytest -q
```

Start the API without a detector to use the photo-quality endpoint:

```bash
uvicorn app.api:app --host 127.0.0.1 --port 8017
```

On Windows PowerShell, configure a trusted local model before using `/inspect`:

```powershell
$env:TOWER_INSPECTION_MODEL_PATH = "C:\models\trusted-best.pt"
uvicorn app.api:app --host 127.0.0.1 --port 8017
```

The model adapter requires compatible locally supplied weights and the optional Ultralytics dependency. The repository does not bundle model weights.

## API

- `GET /health` — service liveness only.
- `GET /model/status` — reports whether trusted local weights are configured.
- `POST /photo-quality` — multipart image field `file`; returns dimensions, luminance/contrast metrics and review flags.
- `POST /inspect` — multipart image field `file`, required `asset_id`, optional `capture_reference`; requires configured local detector weights.

The inspection endpoint rejects unsupported MIME types, oversized payloads and invalid image dimensions. Production deployment additionally requires authentication, authorization, TLS, rate limiting, malware scanning, audit logging, controlled image retention and a documented privacy impact assessment.

## Human review and priority

The detector and triage layer produce candidates for review; they do not declare an asset safe or unsafe. Low-confidence or unknown classes remain reviewable and are never silently treated as clear. The checklist records human observations separately from model detections. High or critical observations must follow the operator's approved competent-person escalation process.

## Upstream engineering references

- [Cell tower antenna detector](https://github.com/sarahsaju/cell-tower-antenna-detector) — Apache-2.0 repository; useful YOLO training/inference and frame-level bounding-box export pattern. Its repository contains a narrow antenna detector, not a complete telecom tower condition-assessment system. Model/data provenance must be independently checked.
- [AI Tower Faults Detection / Nova Grid](https://github.com/Amogha-D-Ankola/AI_Tower_Faults_Detection) — architecture reference for inspection history, report generation, triage and UI. No repository license was identified during review; no source code was copied.
- [AI-Powered Telecom Tower Inspection Drone](https://github.com/zulqarnain345/AI-Powered-Telecom-Tower-Inspection-Drone) — relevant project description, but the repository was empty at review time; no implementation was imported.

## Validation and field-pilot requirements

Automated tests cover schema validation, geometry, triage, report serialization, photo-quality rules and API safety. They do not measure detector accuracy. Before field use:

1. Obtain licensed, authorized tower/antenna imagery with privacy review and documented provenance.
2. Define an operator-approved taxonomy and severity rubric with RAN, TX, OHS and structural engineering SMEs.
3. Define capture SOPs for tower overview, sector, antenna face, mounts, feeder routing, connectors, grounding and tower-member detail.
4. Establish independent labels from competent reviewers and adjudicate disagreements.
5. Split training and evaluation by site/tower and capture session to prevent leakage.
6. Report per-class precision/recall, mAP at documented IoU thresholds, false-negative rate, calibration, performance by distance/viewpoint/weather, image rejection and review time.
7. Complete field acceptance and safety reviews before any operational integration.

## Safety boundary

Do not use this prototype to approve climbing, certify tower integrity, verify antenna azimuth/electrical tilt, establish RF compliance, confirm grounding continuity, or dispatch/close work orders automatically. These require approved procedures, instruments and competent personnel.


## Project 13 site-readiness integration

The repository includes an explicitly synthetic human-observation feed at `sample_data/site_inspection_reports.json`. Project 13 validates the Project 17 report schema, aggregates observations by canonical site ID, and exposes severity counts, review-required status, and SHA-256 evidence digests through its authenticated site-readiness and inspection-summary APIs. Reviewer notes and photo references are not exposed in the summary.

These sample records do not represent actual inspections. All findings remain `human_review_required`; image detections and visual observations are not safety certifications. High/critical counts require the organization's competent-person escalation process.
