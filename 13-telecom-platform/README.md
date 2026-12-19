# 13. Telecom Operations Intelligence API

A read-only application layer connecting Project 12 source reconciliation, Project 11 assurance scoring, Project 14 inventory analytics, Project 15 AI-RAN forecast advisories, and Project 17 human tower-inspection evidence.

## Features
- FastAPI service with public liveness and authenticated business endpoints.
- Bearer tokens configured only through environment variables; fails closed when missing, malformed, duplicated, oversized, or assigned an unsupported role.
- Role-based access: viewer, analyst, admin. Power BI CSV export is analyst/admin only.
- Read-only: no network commands, configuration changes, ticket mutations, or equipment control.
- Structured access logs with validated request IDs and role labels; bearer secrets and request payloads are never logged.
- CSV export formula-injection protection, including leading whitespace and control-character bypasses.
- Exact-key cross-domain site operational-readiness view joining network assurance priority, inventory/BOM readiness, and Project 15 per-cell PRB forecast advisories; duplicate/canonical site keys are rejected rather than guessed.
- Authenticated `/api/v1/ran/advisories` endpoint exposing versioned, advisory-only Ridge forecasts, future-holdout metrics, mandatory approval flags, and an explicit no-network-write boundary.
- Authenticated `/api/v1/inspections/site-summary` and a site-readiness overlay for Project 17 human observations, severity counts, review-required status, and SHA-256 evidence integrity. Raw reviewer notes and photo references are not exposed by the summary endpoint.
- Power BI-compatible site-priority, inventory-position, site-readiness and combined site-operational-readiness CSV exports.
- Configurable network and inventory CSV feed directories; checked-in synthetic feeds are the default.

## Run locally
From this directory:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r ../requirements.txt
```

Set unique secrets before launch:

```bash
# Linux/macOS
export TELECOM_API_KEYS="replace-viewer-secret:viewer,replace-analyst-secret:analyst,replace-admin-secret:admin"
# Windows PowerShell
$env:TELECOM_API_KEYS="replace-viewer-secret:viewer,replace-analyst-secret:analyst,replace-admin-secret:admin"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

## Endpoints
| Method | Endpoint | Access |
|---|---|---|
| GET | /health | Public liveness only |
| GET | /api/v1/assurance/summary | viewer, analyst, admin |
| GET | /api/v1/assurance/priority-queue | viewer, analyst, admin |
| GET | /api/v1/data-quality | viewer, analyst, admin |
| GET | /api/v1/sites/operational-readiness | viewer, analyst, admin |
| GET | /api/v1/ran/advisories | viewer, analyst, admin |
| GET | /api/v1/inspections/site-summary | viewer, analyst, admin |
| GET | /api/v1/powerbi/site-priority.csv | analyst, admin |
| GET | /api/v1/powerbi/site-operational-readiness.csv | analyst, admin |
| GET | /api/v1/inventory/reconciliation | viewer, analyst, admin |
| GET | /api/v1/inventory/site-readiness | viewer, analyst, admin |
| GET | /api/v1/inventory/data-quality | viewer, analyst, admin |
| GET | /api/v1/powerbi/inventory-position.csv | analyst, admin |
| GET | /api/v1/powerbi/site-readiness.csv | analyst, admin |

The combined site view uses deterministically canonicalized numeric `SITE-` identifiers, an outer assurance/inventory join and a one-to-one forecast overlay. It preserves unmatched assurance/inventory records and reports forecast coverage separately; it never fuzzy-matches identifiers. Project 15's forecast values are synthetic and advisory-only, require human approval, and cannot trigger a network action. Project 17 inspection observations remain human-entered, are explicitly labelled synthetic in the sample feed, and always carry `human_review_required`; no photo or AI detection is treated as a safety certification.

## External CSV feeds
By default the service loads synthetic Project 12, Project 14, and Project 17 sample feeds. `TELECOM_INSPECTION_DATA_FILE` can point to a validated JSON feed conforming to the Project 17 report schema. To use authorized, sanitized extracts locally, set `TELECOM_DATA_DIR` to a directory containing `ran.csv`, `transport.csv`, `energy.csv` and `operations.csv`; set `TELECOM_INVENTORY_DATA_DIR` to a directory containing `purchase_orders.csv`, `warehouse_stock.csv`, `site_deployment.csv` and `site_bom.csv`. The service loads feeds at startup; restart it after replacing source files.

## Docker
Copy `.env.example` to `.env` and replace every API-key placeholder with unique secrets. For custom files, copy them into the ignored data and inventory-data folders, then set `TELECOM_DATA_DIR=/data` and `TELECOM_INVENTORY_DATA_DIR=/inventory-data` in `.env`. The compose file mounts both folders read-only.

```bash
docker compose -f compose.yaml up --build
```

The service listens on port 8000. Never commit `.env`.

## Security controls
- The API key parser rejects the entire configuration if any entry is malformed, duplicated, oversized, or uses an unsupported role.
- Caller-supplied request IDs must match a 1–64 character safe character set; invalid values are replaced with server-generated UUIDs.
- CSV fields beginning with formula characters after whitespace/control-prefix normalization are prefixed as text before export.
- Secrets and request bodies are excluded from application access logs.

See [SECURITY_MODEL.md](SECURITY_MODEL.md) for threat boundaries and remaining production controls.

## Container verification
The repository workflow validates the Compose configuration, builds the image, starts it with a read-only root filesystem and dropped capabilities, then smoke-tests health, authenticated assurance, inventory, AI-RAN advisory, tower-inspection summary, forecast-enriched site readiness and Power BI exports. See the [latest portfolio validation report](../docs/VALIDATION_REPORT.md).

## Tests
```bash
python -m pytest -q
```
The API suite covers authentication, CSV safety, inventory endpoints, exact-key site integration, AI-RAN advisory authorization and schema checks, forecast overlays, human tower-inspection report validation, inspection summaries, and canonical site-ID collision rejection (32 test cases).

## Operational boundaries
This is a portfolio-grade reference implementation, not a production-secured carrier service. Use a managed secret store, TLS ingress, network restrictions, gateway rate limits, credential rotation/revocation, enterprise identity and scoped authorization before deployment. The demo loads checked-in synthetic CSV feeds by default and can read authorized, sanitized CSV extracts from configured directories. It still has no live OSS/BSS, EMS/NMS, ERP, warehouse, ticketing or power-system API connector. All outputs are advisory; human review is required and the service cannot issue network commands.
