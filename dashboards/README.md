# Telecom Operations Intelligence Dashboard

A runnable Streamlit dashboard for the portfolio's Project 13 read-only API. It provides executive site-priority views, network assurance, AI-RAN forecast evaluation, inventory reconciliation, field-inspection summaries, data-quality visibility and analyst CSV exports.

## Run locally

From the repository root:

~~~bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r dashboards/requirements.txt
~~~

Start Project 13 in a separate terminal using its [README instructions](../13-telecom-platform/README.md). Configure a viewer token for dashboard pages:

~~~bash
# Linux/macOS
export TELECOM_API_BASE_URL="http://127.0.0.1:8000"
export TELECOM_API_TOKEN="your-viewer-token"
streamlit run dashboards/app.py
~~~

~~~powershell
# Windows PowerShell
$env:TELECOM_API_BASE_URL = "http://127.0.0.1:8000"
$env:TELECOM_API_TOKEN = "your-viewer-token"
streamlit run dashboards/app.py
~~~

Alternatively, enter the API URL and bearer token in the sidebar. The token field is masked. For remote APIs, HTTPS is required; TLS certificate verification remains enabled.

## Dashboard pages

1. Executive overview — site priority distribution, domain risk profile and review queue.
2. Network assurance — region/priority filtering and cross-domain site readiness.
3. AI-RAN advisory — Ridge/seasonal-naive holdout metrics and per-cell advisory candidates.
4. Inventory — PO, stock, deployment and site BOM readiness.
5. Field inspection — human-observation severity and review-required summaries.
6. Data quality — source quality payloads and interpretation safeguards.
7. Power BI exports — CSV downloads for analyst/admin roles.

## Security and data boundaries

- Dashboard calls are read-only GET requests to documented Project 13 endpoints.
- Bearer credentials are not displayed or written to dashboard files.
- API requests use explicit timeouts and TLS certificate verification.
- The dashboard rejects remote HTTP URLs; HTTP is allowed only for localhost development.
- Project 13 remains responsible for authentication, authorization and export permissions.
- Synthetic demonstration feeds are the default. Forecast and inspection evidence are labelled advisory/human-review-only.
- No dashboard control can create a ticket, alter configuration, invoke an xApp/rApp or execute a network action.

## Validation status

The dashboard client is implemented against the documented Project 13 response contracts. It has not yet been run in a live local environment in this session. Run Project 13's API tests, then verify viewer access and analyst/admin CSV export permissions. This is not a deployed Power BI workspace or production operator integration.
