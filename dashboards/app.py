"""Streamlit dashboard for the read-only Telecom Operations Intelligence API.

Run from the repository root:
    streamlit run dashboards/app.py

Configure TELECOM_API_BASE_URL and TELECOM_API_TOKEN in the environment,
or enter a short-lived bearer token in the sidebar. Tokens are never displayed.
"""
from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(
    page_title="Telecom Operations Intelligence",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_PATHS = {
    "health": "/health",
    "priority": "/api/v1/assurance/priority-queue",
    "summary": "/api/v1/assurance/summary",
    "quality": "/api/v1/data-quality",
    "site_readiness": "/api/v1/sites/operational-readiness",
    "ran": "/api/v1/ran/advisories",
    "inspection": "/api/v1/inspections/site-summary",
    "inventory": "/api/v1/inventory/reconciliation",
    "inventory_readiness": "/api/v1/inventory/site-readiness",
}
EXPORT_PATHS = {
    "Site priority": "/api/v1/powerbi/site-priority.csv",
    "Combined site operational readiness": "/api/v1/powerbi/site-operational-readiness.csv",
    "Inventory position": "/api/v1/powerbi/inventory-position.csv",
    "Site BOM readiness": "/api/v1/powerbi/site-readiness.csv",
}


def validate_base_url(value: str) -> str:
    value = value.strip().rstrip("/")
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Enter a complete HTTP(S) API base URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("API URL must not contain credentials, query parameters or fragments.")
    if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Use HTTPS for remote API connections. HTTP is allowed only for localhost.")
    return value


@st.cache_data(ttl=60, show_spinner=False)
def get_json(base_url: str, token: str, path: str) -> Any:
    response = requests.get(
        base_url + path,
        headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
        timeout=(3, 20),
        verify=True,
    )
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=60, show_spinner=False)
def get_csv(base_url: str, token: str, path: str) -> pd.DataFrame:
    response = requests.get(
        base_url + path,
        headers={"Authorization": "Bearer " + token, "Accept": "text/csv"},
        timeout=(3, 30),
        verify=True,
    )
    response.raise_for_status()
    from io import StringIO
    return pd.read_csv(StringIO(response.text))


def records(payload: Any) -> pd.DataFrame:
    if isinstance(payload, list):
        return pd.DataFrame([row for row in payload if isinstance(row, dict)])
    if isinstance(payload, dict):
        for key in ("records", "items", "results", "data"):
            value = payload.get(key)
            if isinstance(value, list):
                return pd.DataFrame([row for row in value if isinstance(row, dict)])
    return pd.DataFrame()


def number(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
        return result if pd.notna(result) else default
    except (TypeError, ValueError):
        return default


def show_error(label: str, exc: Exception) -> None:
    # Avoid printing request headers or bearer credentials.
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        st.warning(f"{label}: API returned HTTP {exc.response.status_code}. Check endpoint permissions and API configuration.")
    elif isinstance(exc, requests.RequestException):
        st.warning(f"{label}: API connection failed. Check the base URL, TLS certificate and service availability.")
    else:
        st.warning(f"{label}: {type(exc).__name__}. Check the API response contract.")


def main() -> None:
    st.title("Telecom Operations Intelligence")
    st.caption("Integrated network assurance, AI-RAN forecast advisories, inventory readiness and field-inspection evidence.")
    st.info("Portfolio demonstration mode: default repository feeds are synthetic. Forecasts are advisory-only; inspection observations require human review. This dashboard cannot issue network commands.")

    with st.sidebar:
        st.header("API connection")
        default_url = os.getenv("TELECOM_API_BASE_URL", "http://127.0.0.1:8000")
        raw_url = st.text_input("API base URL", value=default_url)
        token = os.getenv("TELECOM_API_TOKEN", "")
        if not token:
            token = st.text_input("Bearer token", type="password", help="Use a viewer token for read-only pages. Analyst/admin is required for CSV exports.")
        refresh = st.button("Refresh data", use_container_width=True)
        if refresh:
            st.cache_data.clear()
        st.caption("Data cache: 60 seconds. Credentials are not shown or written to dashboard files.")

    try:
        base_url = validate_base_url(raw_url)
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    try:
        health = requests.get(base_url + API_PATHS["health"], timeout=(3, 10), verify=True)
        health.raise_for_status()
        st.sidebar.success("API reachable")
    except requests.RequestException as exc:
        show_error("Health check", exc)
        st.stop()

    if not token:
        st.warning("Enter a bearer token or configure TELECOM_API_TOKEN to load protected portfolio data.")
        st.stop()

    payloads: dict[str, Any] = {}
    failures: dict[str, Exception] = {}
    for key in ("priority", "summary", "quality", "site_readiness", "ran", "inspection", "inventory", "inventory_readiness"):
        try:
            payloads[key] = get_json(base_url, token, API_PATHS[key])
        except Exception as exc:  # Streamlit presents a safe, non-secret diagnostic.
            failures[key] = exc

    if failures:
        with st.expander(f"API data warnings ({len(failures)})", expanded=True):
            for key, exc in failures.items():
                show_error(key.replace("_", " ").title(), exc)

    priority = records(payloads.get("priority", []))
    readiness = records(payloads.get("site_readiness", []))
    inspections = records(payloads.get("inspection", []))
    inventory = records(payloads.get("inventory", []))
    inventory_readiness = records(payloads.get("inventory_readiness", []))
    ran = payloads.get("ran", {}) if isinstance(payloads.get("ran"), dict) else {}
    evaluation = ran.get("evaluation", {}) if isinstance(ran, dict) else {}
    candidates = records(ran.get("advisory_candidates", []) if isinstance(ran, dict) else [])

    total_sites = int(priority["site_id"].nunique()) if "site_id" in priority else len(priority)
    high_count = int(priority["priority"].astype(str).str.lower().isin(["high", "critical"]).sum()) if "priority" in priority else 0
    avg_readiness = number(readiness["readiness_pct"].mean()) if "readiness_pct" in readiness else float("nan")
    forecast_count = len(candidates)
    forecast_high = int((candidates["predicted_value"] >= candidates["threshold"]).sum()) if {"predicted_value", "threshold"}.issubset(candidates.columns) else 0
    review_count = int(inspections["inspection_review_required"].fillna(False).astype(bool).sum()) if "inspection_review_required" in inspections else 0

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Assessed sites", f"{total_sites:,}")
    m2.metric("High / critical sites", f"{high_count:,}")
    m3.metric("Average BOM readiness", f"{avg_readiness:.1f}%" if pd.notna(avg_readiness) else "N/A")
    m4.metric("RAN forecast candidates", f"{forecast_count:,}", help="Synthetic daily per-cell forecasts; advisory only.")
    m5.metric("Inspection reports for review", f"{review_count:,}")

    tabs = st.tabs(["Executive overview", "Network assurance", "AI-RAN advisory", "Inventory", "Field inspection", "Data quality", "Power BI exports"])

    with tabs[0]:
        left, right = st.columns(2)
        with left:
            st.subheader("Site priority distribution")
            if "priority" in priority and not priority.empty:
                counts = priority["priority"].astype(str).value_counts().rename_axis("priority").reset_index(name="sites")
                st.plotly_chart(px.bar(counts, x="priority", y="sites", title="Sites by advisory priority"), use_container_width=True)
            else:
                st.info("Priority data is unavailable.")
        with right:
            st.subheader("Domain risk profile")
            risk_cols = [c for c in ("ran_risk", "transport_risk", "operations_risk", "energy_risk") if c in priority]
            if risk_cols and not priority.empty:
                means = priority[risk_cols].apply(pd.to_numeric, errors="coerce").mean().rename_axis("domain").reset_index(name="mean_score")
                st.plotly_chart(px.bar(means, x="domain", y="mean_score", title="Mean domain risk component"), use_container_width=True)
            else:
                st.info("Domain risk components are unavailable.")
        st.subheader("Highest-priority site review queue")
        if not priority.empty:
            display_cols = [c for c in ("site_id", "region", "priority_score", "priority", "recommended_action") if c in priority]
            st.dataframe(priority[display_cols].head(20), use_container_width=True, hide_index=True)
        else:
            st.info("No site-priority records returned.")

    with tabs[1]:
        st.subheader("Network assurance queue")
        if not priority.empty:
            if "region" in priority:
                regions = sorted(priority["region"].dropna().astype(str).unique())
                selected = st.multiselect("Region", regions, default=regions)
                view = priority[priority["region"].astype(str).isin(selected)]
            else:
                view = priority
            if "priority" in view:
                levels = sorted(view["priority"].dropna().astype(str).unique())
                selected_levels = st.multiselect("Priority", levels, default=levels)
                view = view[view["priority"].astype(str).isin(selected_levels)]
            st.dataframe(view, use_container_width=True, hide_index=True)
        else:
            st.info("Assurance records are unavailable.")
        if not readiness.empty:
            st.subheader("Cross-domain site operational readiness")
            st.dataframe(readiness, use_container_width=True, hide_index=True)

    with tabs[2]:
        st.subheader("AI-RAN forecast evaluation")
        st.caption("Project 15 uses synthetic daily KPM-style data, a chronological future holdout and a Ridge model compared with a seasonal-naive baseline.")
        if evaluation:
            cols = st.columns(4)
            cols[0].metric("Ridge MAE", f"{number(evaluation.get('ridge_mae')):.3f} pp")
            cols[1].metric("Naive MAE", f"{number(evaluation.get('seasonal_naive_mae')):.3f} pp")
            cols[2].metric("Ridge RMSE", f"{number(evaluation.get('ridge_rmse')):.3f} pp")
            cols[3].metric("Holdout rows", f"{int(number(evaluation.get('holdout_rows'))):,}")
            st.caption(f"Holdout begins: {evaluation.get('holdout_start', 'not supplied')}")
        if not candidates.empty:
            if {"site_id", "cell_id", "predicted_value", "threshold"}.issubset(candidates.columns):
                candidates["threshold_status"] = candidates.apply(
                    lambda row: "threshold_exceeded" if number(row["predicted_value"]) >= number(row["threshold"]) else "below_threshold",
                    axis=1,
                )
            st.metric("Candidates at / above threshold", f"{forecast_high:,}")
            st.dataframe(candidates, use_container_width=True, hide_index=True)
        else:
            st.info("No forecast candidates returned.")
        st.warning("These forecasts are synthetic, daily and advisory-only. They are not A1 policies, optimization commands or live RIC outputs.")

    with tabs[3]:
        st.subheader("Inventory reconciliation")
        if not inventory.empty:
            numeric_cols = [c for c in ("ordered_qty", "delivered_qty", "open_order_qty", "available_qty", "deployed_qty", "shortfall_qty") if c in inventory]
            if numeric_cols:
                totals = inventory[numeric_cols].apply(pd.to_numeric, errors="coerce").sum().rename_axis("measure").reset_index(name="quantity")
                st.plotly_chart(px.bar(totals, x="measure", y="quantity", title="Portfolio inventory quantities"), use_container_width=True)
            st.dataframe(inventory, use_container_width=True, hide_index=True)
        else:
            st.info("Inventory reconciliation data is unavailable.")
        if not inventory_readiness.empty:
            st.subheader("Site BOM readiness")
            st.dataframe(inventory_readiness, use_container_width=True, hide_index=True)

    with tabs[4]:
        st.subheader("Human inspection evidence")
        if not inspections.empty:
            severity_cols = [c for c in ("inspection_low_observation_count", "inspection_medium_observation_count", "inspection_high_observation_count", "inspection_critical_observation_count") if c in inspections]
            if severity_cols:
                severity = inspections[severity_cols].apply(pd.to_numeric, errors="coerce").sum().rename_axis("severity").reset_index(name="observations")
                st.plotly_chart(px.bar(severity, x="severity", y="observations", title="Human-observed findings by severity"), use_container_width=True)
            safe_cols = [c for c in inspections.columns if c not in {"inspection_ids", "inspection_evidence_sha256"}]
            st.dataframe(inspections[safe_cols], use_container_width=True, hide_index=True)
        else:
            st.info("No inspection summary records returned.")
        st.warning("Inspection observations remain human-review-required. Visual evidence is not structural, electrical, RF or climbing-safety certification.")

    with tabs[5]:
        st.subheader("Source and data-quality evidence")
        st.json(payloads.get("quality", {"status": "not available"}), expanded=True)
        st.subheader("Inventory data quality")
        try:
            inv_quality = get_json(base_url, token, "/api/v1/inventory/data-quality")
            st.json(inv_quality, expanded=True)
        except Exception as exc:
            show_error("Inventory data quality", exc)
        st.subheader("Portfolio interpretation")
        st.markdown("- Missing source values are unknown, not healthy.\n- Synthetic demo values must not be presented as live operator KPIs.\n- Risk scores use illustrative rules and require domain-owner approval.\n- Forecast and inspection evidence remain advisory / human-reviewed.")

    with tabs[6]:
        st.subheader("Power BI-compatible CSV exports")
        st.caption("Exports require analyst or admin credentials. Viewer credentials can use the read-only JSON pages above.")
        for label, path in EXPORT_PATHS.items():
            export_key = "prepare_" + path
            if st.button(f"Prepare {label} CSV", key=export_key):
                try:
                    frame = get_csv(base_url, token, path)
                    st.download_button(
                        label=f"Download {label} CSV",
                        data=frame.to_csv(index=False).encode("utf-8"),
                        file_name=path.rsplit("/", 1)[-1],
                        mime="text/csv",
                        key="download_" + path,
                    )
                    st.caption(f"{len(frame):,} rows · {len(frame.columns):,} columns")
                except Exception as exc:
                    show_error(label, exc)

    st.divider()
    st.caption("Telecom ML & AI Engineering portfolio · Read-only dashboard · Synthetic demonstration feeds by default · No network-control capability")


if __name__ == "__main__":
    main()
