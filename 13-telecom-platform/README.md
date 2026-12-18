# 13. Telecom Operations Intelligence API

A read-only application layer connecting Project 12 source reconciliation to Project 11 assurance scoring.

## Features
- FastAPI service with public liveness and authenticated business endpoints.
- Bearer tokens configured only through environment variables; fails closed without configuration.
- Role-based access: viewer, analyst, admin. Power BI CSV export is analyst/admin only.
- Read-only: no network commands, configuration changes, ticket mutations, or equipment control.
- Structured access logs with request IDs and role labels; bearer secrets are never logged.
- Power BI-compatible site-priority, inventory-position and site-readiness CSV exports.
- Configurable network and inventory CSV feed directories; checked-in synthetic feeds are the default.

## Run locally
From this directory:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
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
| GET | /api/v1/powerbi/site-priority.csv | analyst, admin |
| GET | /api/v1/inventory/reconciliation | viewer, analyst, admin |
| GET | /api/v1/inventory/site-readiness | viewer, analyst, admin |
| GET | /api/v1/inventory/data-quality | viewer, analyst, admin |
| GET | /api/v1/powerbi/inventory-position.csv | analyst, admin |
| GET | /api/v1/powerbi/site-readiness.csv | analyst, admin |

Example:
```bash
curl -H "Authorization: Bearer YOUR_VIEWER_TOKEN" http://127.0.0.1:8000/api/v1/assurance/priority-queue
```

## External CSV feeds

By default the service loads the synthetic Project 12 and Project 14 sample feeds. To use authorized, sanitized extracts locally, set:

- TELECOM_DATA_DIR to a directory containing ran.csv, transport.csv, energy.csv and operations.csv.
- TELECOM_INVENTORY_DATA_DIR to a directory containing purchase_orders.csv, warehouse_stock.csv, site_deployment.csv and site_bom.csv.

The required columns and validation rules are documented in the Project 12 and Project 14 READMEs. The service loads feeds at startup; restart it after replacing source files.

## Docker
Copy .env.example to .env and replace every API-key placeholder with unique secrets. For custom files, copy them into the ignored data and inventory-data folders, then set TELECOM_DATA_DIR=/data and TELECOM_INVENTORY_DATA_DIR=/inventory-data in .env. The compose file mounts both folders read-only. Then run:
```bash
docker compose -f compose.yaml up --build
```
The service listens on port 8000. Never commit .env.

## Container verification

The repository workflow validates the Compose configuration, builds the image, starts it with a read-only root filesystem and dropped capabilities, then smoke-tests health, authenticated assurance access, inventory readiness and Power BI exports. The combined 14-project pipeline passed in [workflow run 50247987210](https://github.com/DJM2050/Telecom-ML-AI-Engineering/actions/runs/50248407175).

## Tests
```bash
python -m pytest -q
```

## Security and operational boundaries
This is a portfolio-grade reference implementation, not a production-secured carrier service. Use a managed secret store, TLS ingress, network restrictions, gateway rate limits, credential rotation/revocation, enterprise identity and scoped authorization before deployment. Logs omit credentials and payload bodies; protect log retention. The demo loads checked-in synthetic CSV feeds by default and can read authorized, sanitized CSV extracts from configured directories. It still has no live OSS/BSS, EMS/NMS, ERP, warehouse, ticketing or power-system API connector. All outputs are advisory; human review is required and the service cannot issue network commands.
