# 17 — Tower & Antenna Inspection Evidence

**Status: prototype implementation; automated tests pending CI.**

A field-inspection support utility for telecom tower structures, antenna mounts, feeders/connectors, and visible site-safety context. It combines conservative image-usability checks with a structured human-observation checklist and evidence-bound report output.

## What it does

- Validates JPEG, PNG, and WEBP uploads; rejects invalid formats and empty payloads.
- Reports image dimensions, mean luminance, contrast, and conservative flags for low resolution, under/overexposure, and low contrast.
- Provides a controlled taxonomy for human-entered observations covering tower steel, antenna/mounts, feeders/connectors, and visible safety context.
- Requires reviewer, photo reference, and evidence note for every observation.
- Produces a versioned JSON report with explicit human-review status and technical limitations.
- Exposes a read-only FastAPI image-quality endpoint with an 8 MiB upload limit.

## Important engineering boundary

This release does **not** detect corrosion, cracks, deformation, antenna alignment, missing bolts, cable defects, grounding defects, or safety violations automatically. The image pipeline measures whether a photo may be suitable for review; it does not infer asset condition. The checklist records observations made by a qualified human reviewer. A visual appearance is not a confirmed defect.

A photograph cannot establish tower structural integrity, bolt torque, verticality/plumb, antenna azimuth or electrical tilt, VSWR, PIM, grounding continuity, lightning protection performance, or electrical safety. These require approved field procedures, instruments, and competent personnel. Do not use this prototype to approve climbing, certify a tower, close a defect, or dispatch work automatically. Critical findings must follow the operator's approved escalation process.

## Run

From repository root:

```bash
python -m pip install -r requirements.txt
python -m pip install -r 17-tower-antenna-inspection/requirements.txt
cd 17-tower-antenna-inspection
python -m pytest -q
uvicorn app.api:app --app-dir src --host 127.0.0.1 --port 8001
```

For local imports, run tests from this project directory. Set `PYTHONPATH=src` when starting the API.

## API

- `GET /health`
- `POST /v1/photo-quality` multipart field `file`

The endpoint returns image usability metrics only. It does not return defect predictions or engineering approval.

## Validation plan before field pilot

1. Agree an operator-approved inspection taxonomy and severity matrix with RAN, TX, OHS, and structural engineering.
2. Collect explicitly authorized, geotag/privacy-reviewed images with site/equipment identifiers pseudonymized.
3. Define image capture SOPs: overview, sector, antenna face, mounts, feeder routing, connectors, grounding and tower-member detail; retain scale/context and timestamps.
4. Establish independent labels by at least two competent reviewers, adjudicate disagreements, and split by site/tower to prevent leakage.
5. Benchmark image quality rejection, inter-rater agreement, class-level precision/recall, false-negative rate, calibration, and review time before any ML defect detector is considered.

No real site imagery or field performance is claimed.
