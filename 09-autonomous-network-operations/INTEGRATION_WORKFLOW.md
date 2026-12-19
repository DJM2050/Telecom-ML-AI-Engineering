# Cross-Project Evidence Workflow

## Objective
Demonstrate a traceable, simulation-only path across Projects 06, 08, 10, 13, and 09.

## Data flow
1. Project 06 generates synthetic KPI telemetry and evaluates robust MAD and Isolation Forest on a chronological holdout.
2. A detected synthetic throughput-drop event is selected as an evidence record.
3. Project 08 retrieves approved radio runbook passages for a human-authored troubleshooting query.
4. Project 10 compares a deterministic baseline with a synthetic six-site outage stress scenario; its result is labelled as scenario context, not a live twin or prediction.\n5. Project 13 is called through its authenticated viewer API contract (in-process TestClient, synthetic credentials and feeds) to retrieve site operational readiness. The returned site record integrates Project 11 assurance, Project 14 inventory/BOM, Project 15 AI-RAN forecast advisories, and Project 17 human-observation inspection summaries.
5. Project 09 binds the anomaly event ID, primary RAG citation ID, and site-readiness site ID plus the SHA-256 digest of the returned readiness record into the proposal evidence digest.
6. A separate simulated administrator approves the proposal; Project 09 simulates the approved workflow and verifies its hash-chained audit.

## Human decision boundary
The demonstration action is explicitly selected by the operator. Neither the anomaly detector nor the retrieval system selects a network action or asserts that a restart is the correct remediation. Site readiness and the digital-twin stress scenario are additional operational context, not automated go/no-go rules or remediation recommendations. Retrieved passages and site metrics are evidence for human review, not authorization to change a network.

## Safety boundary
All inputs are synthetic. Project 13 is exercised in-process through its authenticated API contract; no external HTTP request is made. The action is simulated. No live network adapter, vendor API, OSS/NMS, RIC, or production ticketing system is called. The output sets `real_network_execution=false`.

## Reproduction
```bash
python end_to_end_workflow.py --output-dir reports/integrated
python -m pytest -q
```
