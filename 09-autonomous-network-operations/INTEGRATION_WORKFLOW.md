# Cross-Project Evidence Workflow

## Objective
Demonstrate a traceable, simulation-only path across Projects 06, 08, and 09.

## Data flow
1. Project 06 generates synthetic KPI telemetry and evaluates robust MAD and Isolation Forest on a chronological holdout.
2. A detected synthetic throughput-drop event is selected as an evidence record.
3. Project 08 retrieves approved radio runbook passages for a human-authored troubleshooting query.
4. Project 09 binds the anomaly event ID and primary RAG citation ID into a proposal evidence digest.
5. A separate simulated administrator approves the proposal.
6. Project 09 simulates the approved workflow and verifies its hash-chained audit.

## Human decision boundary
The demonstration action is explicitly selected by the operator. Neither the anomaly detector nor the retrieval system selects a network action or asserts that a restart is the correct remediation. Retrieved passages are evidence for review, not authorization to change a network.

## Safety boundary
All inputs are synthetic. The action is simulated. No live network adapter, vendor API, OSS/NMS, RIC, or production ticketing system is called. The output sets `real_network_execution=false`.

## Reproduction
```bash
python end_to_end_workflow.py --output-dir reports/integrated
python -m pytest -q
```
