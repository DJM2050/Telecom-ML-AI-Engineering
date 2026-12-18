# Tower and Antenna Inspection Extension

## Scope

This extension adds a six-class synthetic image-pattern pipeline and a human-reviewed inspection-record contract to Project 16. It is intended to demonstrate software structure, data validation, model training mechanics and evidence capture for telecom tower and antenna inspection.

The synthetic labels are **not detected equipment defects**:

- `panel_antenna_like`
- `microwave_dish_like`
- `feeder_cable_like`
- `mount_hardware_like`
- `corrosion_pattern_like`
- `obstruction_pattern_like`

The images are generated geometric patterns. They do not depict real towers, antennas, mount assemblies, cable routing, corrosion, wind loading, alignment, grounding, lightning protection or structural conditions. Model confidence is not a probability of safety or failure.

## Run

From this directory:

```bash
python -m pip install -r ../requirements.txt
python -m pip install -r requirements-vision.txt
python scripts/train_tower.py --epochs 3 --samples 240
pytest -q
```

The training script writes `models/tower_antenna_cnn.pt` and `models/tower_antenna_metadata.json`. Generated model artifacts are not committed.

## Human inspection record

`telecom_vision.tower_inspection.validate_inspection_record` validates site and asset identifiers, timezone-aware capture time, approved component taxonomy, reviewer identity, severity and disposition. The returned record explicitly sets `human_review_required=true` and `automated_work_order=false`.

The taxonomy covers tower structure, panel antenna, microwave dish, mount bracket, feeder cable, connector, grounding bond and lightning protection. It is a record schema, not a computer-vision detector.

## Field evidence needed before operational use

1. Obtain written authorization for tower/site imagery and define privacy, retention, access and geolocation controls.
2. Build a component-level image protocol: asset identifiers, capture angle/distance, scale reference, lighting, weather, timestamp and image-quality acceptance.
3. Create an expert-labelled corpus with defect definitions and severity rubric; use independent reviewers and adjudication.
4. Split by site and asset, not random image rows, to prevent near-duplicate leakage. Hold out sites and dates for external validation.
5. Report per-class precision/recall, macro-F1, confusion matrix, calibration, false-negative rate for critical findings and abstention rate.
6. Keep structural integrity, antenna alignment, RF performance, grounding and lightning protection assessments with qualified field engineers and approved instruments.
7. Integrate findings into work management only after human approval, role-based access, audit logging and change control.

## Safety boundary

Do not use this prototype to determine whether a tower is safe to climb, certify structural integrity, assess wind loading, verify antenna alignment, confirm RF exposure compliance, or issue maintenance orders. A qualified tower/structural engineer and authorized RF/field personnel must make those decisions using approved procedures and instruments.
