"""Read-only API for the synthetic telecom integration and assurance demo."""
from __future__ import annotations
import csv, io, json, logging, os, re, secrets, sys, uuid
from pathlib import Path
from functools import lru_cache
from copy import deepcopy
from datetime import datetime
from hashlib import sha256
from typing import Callable
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "12-telecom-data-integration"))
sys.path.insert(0, str(REPO_ROOT / "11-integrated-network-assurance"))
sys.path.insert(0, str(REPO_ROOT / "14-telecom-inventory-analytics"))
sys.path.insert(0, str(REPO_ROOT / "15-ai-ran-kpi-forecasting-rapp"))
sys.path.insert(0, str(REPO_ROOT / "17-tower-antenna-inspection" / "src"))
from source_reconciliation import reconcile_sources
from assurance_pipeline import build_summary, prioritize_sites
from inventory_reconciliation import reconcile_inventory
from rapp_forecasting import make_synthetic_kpm_data, evaluate_forecaster, create_advisory_candidates
from tower_inspection.checklist import Observation

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger("telecom_platform")
bearer = HTTPBearer(auto_error=False)
VALID_ROLES = {"viewer", "analyst", "admin"}
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
MAX_API_KEY_LENGTH = 256



@lru_cache(maxsize=1)
def build_rapp_advisory_state() -> dict:
    """Build deterministic synthetic AI-RAN forecasts and advisory-only candidates."""
    frame = make_synthetic_kpm_data(days=120, sites=3, seed=51)
    evaluation = evaluate_forecaster(frame)
    threshold = 80.0
    candidates = create_advisory_candidates(frame, evaluation["model"], threshold=threshold)
    return {
        "evaluation": {
            "model_family": "Ridge",
            "holdout_start": evaluation["cutoff"].isoformat(),
            "ridge_mae": round(evaluation["ridge_mae"], 4),
            "ridge_rmse": round(evaluation["ridge_rmse"], 4),
            "seasonal_naive_mae": round(evaluation["naive_mae"], 4),
            "seasonal_naive_rmse": round(evaluation["naive_rmse"], 4),
            "holdout_rows": int(len(evaluation["holdout"])),
        },
        "threshold_pct": threshold,
        "advisory_candidates": candidates,
        "data_classification": "synthetic demonstration data",
        "execution_boundary": "advisory_only_no_network_write_path",
    }


INSPECTION_SEVERITIES = {"low", "medium", "high", "critical"}
INSPECTION_CLASSIFICATIONS = {"synthetic demonstration data", "authorized sanitized operator data"}


def load_site_inspection_reports(path: str | Path) -> dict:
    """Validate Project 17 human-observation reports before site-level aggregation."""
    source_path = Path(path)
    if not source_path.is_file() or source_path.stat().st_size > 5 * 1024 * 1024:
        raise ValueError("Tower inspection feed must exist and be no larger than 5 MiB")
    payload = json.loads(source_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != "1.0":
        raise ValueError("Tower inspection feed must use schema_version 1.0")
    if payload.get("source_project") != "17-tower-antenna-inspection":
        raise ValueError("Tower inspection feed source_project is invalid")
    classification = payload.get("data_classification")
    if classification not in INSPECTION_CLASSIFICATIONS:
        raise ValueError("Tower inspection feed data_classification is unsupported")
    records = payload.get("records")
    if not isinstance(records, list) or len(records) > 1000:
        raise ValueError("Tower inspection feed records must be a list of at most 1000 reports")
    seen_ids = set()
    validated = []
    for record in records:
        if not isinstance(record, dict) or record.get("schema_version") != "1.0":
            raise ValueError("Each tower inspection record must use schema_version 1.0")
        for field in ("inspection_id", "site_id", "reviewer"):
            value = record.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Tower inspection {field} is required")
        inspection_id = record["inspection_id"].strip()
        if inspection_id in seen_ids:
            raise ValueError("Tower inspection inspection_id values must be unique")
        seen_ids.add(inspection_id)
        if record.get("workflow_status") != "human_review_required":
            raise ValueError("Tower inspection reports must remain human_review_required")
        created_at = record.get("created_at")
        if not isinstance(created_at, str):
            raise ValueError("Tower inspection created_at must be an ISO timestamp")
        try:
            timestamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("Tower inspection created_at must be an ISO timestamp") from exc
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("Tower inspection created_at must include a timezone")
        observations = record.get("observations")
        if not isinstance(observations, list) or len(observations) > 100:
            raise ValueError("Tower inspection observations must be a list")
        for observation in observations:
            if not isinstance(observation, dict):
                raise ValueError("Tower inspection observations must contain objects")
            for field in ("component_group", "finding", "evidence_note", "reviewer", "photo_id"):
                value = observation.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Tower inspection observation {field} is required")
            if observation.get("severity") not in INSPECTION_SEVERITIES:
                raise ValueError("Tower inspection observation severity is invalid")
            try:
                Observation(**observation).validate()
            except (TypeError, ValueError) as exc:
                raise ValueError("Tower inspection observation does not match the Project 17 schema") from exc
        if (not isinstance(record.get("photo_quality"), list) or len(record["photo_quality"]) > 100
                or not isinstance(record.get("limitations"), list) or len(record["limitations"]) > 20):
            raise ValueError("Tower inspection photo_quality and limitations must be lists")
        normalized = dict(record)
        normalized["inspection_id"] = inspection_id
        normalized["site_id"] = record["site_id"].strip()
        normalized["_observation_count"] = len(observations)
        normalized["_high_count"] = sum(item["severity"] == "high" for item in observations)
        normalized["_critical_count"] = sum(item["severity"] == "critical" for item in observations)
        normalized["_medium_count"] = sum(item["severity"] == "medium" for item in observations)
        normalized["_low_count"] = sum(item["severity"] == "low" for item in observations)
        normalized["_evidence_sha256"] = sha256(
            json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        validated.append(normalized)
    return {"records": validated, "data_classification": classification}


def build_inspection_site_summary(records: list[dict], classification: str):
    """Aggregate human inspection observations by deterministic canonical site ID."""
    import pandas as pd

    columns = [
        "site_key", "inspection_site_id", "inspection_report_count",
        "inspection_observation_count", "inspection_high_observation_count",
        "inspection_critical_observation_count", "inspection_medium_observation_count",
        "inspection_low_observation_count", "inspection_last_created_at",
        "inspection_ids", "inspection_evidence_sha256", "inspection_workflow_status",
        "inspection_review_required", "inspection_execution_enabled",
        "inspection_data_classification", "inspection_source_project",
    ]
    if not records:
        return pd.DataFrame(columns=columns)
    frame = pd.DataFrame(records)
    mapping = _site_key_map(frame, "tower inspection reports")
    frame["site_key"] = mapping["site_key"].values
    summary = frame.groupby("site_key", as_index=False).agg(
        inspection_site_id=("site_id", "first"),
        inspection_report_count=("inspection_id", "nunique"),
        inspection_observation_count=("_observation_count", "sum"),
        inspection_high_observation_count=("_high_count", "sum"),
        inspection_critical_observation_count=("_critical_count", "sum"),
        inspection_medium_observation_count=("_medium_count", "sum"),
        inspection_low_observation_count=("_low_count", "sum"),
        inspection_last_created_at=("created_at", "max"),
        inspection_ids=("inspection_id", lambda values: ";".join(sorted(map(str, values)))),
        inspection_evidence_sha256=("_evidence_sha256", lambda values: sha256(
            "|".join(sorted(map(str, values))).encode("utf-8")
        ).hexdigest()),
    )
    summary["inspection_workflow_status"] = "human_review_required"
    summary["inspection_review_required"] = True
    summary["inspection_execution_enabled"] = False
    summary["inspection_data_classification"] = classification
    summary["inspection_source_project"] = "17-tower-antenna-inspection"
    return summary[columns]

def build_demo_state() -> dict:
    sample_dir = Path(os.getenv("TELECOM_DATA_DIR", REPO_ROOT / "12-telecom-data-integration" / "sample_data")).expanduser()
    paths = {name: sample_dir / f"{name}.csv" for name in ("ran", "transport", "energy", "operations")}
    canonical, quality = reconcile_sources(paths)
    queue = prioritize_sites(canonical)
    inventory_dir = Path(os.getenv("TELECOM_INVENTORY_DATA_DIR", REPO_ROOT / "14-telecom-inventory-analytics" / "sample_data")).expanduser()
    inventory_paths = {
        "purchase_orders": inventory_dir / "purchase_orders.csv",
        "warehouse_stock": inventory_dir / "warehouse_stock.csv",
        "site_deployment": inventory_dir / "site_deployment.csv",
        "site_bom": inventory_dir / "site_bom.csv",
    }
    inventory = reconcile_inventory(inventory_paths)
    rapp_state = deepcopy(build_rapp_advisory_state())
    inspection_path = Path(os.getenv("TELECOM_INSPECTION_DATA_FILE", REPO_ROOT / "17-tower-antenna-inspection" / "sample_data" / "site_inspection_reports.json")).expanduser()
    inspection_payload = load_site_inspection_reports(inspection_path)
    inspection_summary = build_inspection_site_summary(
        inspection_payload["records"], inspection_payload["data_classification"]
    )
    return {"canonical": canonical, "quality": quality, "queue": queue,
            "summary": build_summary(queue), "inventory": inventory,
            "rapp_advisory_state": rapp_state,
            "rapp_advisories": rapp_state["advisory_candidates"],
            "inspection_reports": inspection_payload["records"],
            "inspection_site_summary": inspection_summary,
            "classification": "synthetic demonstration data"}


def canonical_site_key(value: str) -> str:
    """Normalize SITE numeric suffix zero-padding without fuzzy matching."""
    raw = str(value).strip().upper()
    match = re.fullmatch(r"SITE-(\d+)", raw)
    return f"SITE-{int(match.group(1))}" if match else raw


def _site_key_map(frame, source_name: str):
    """Build an unambiguous source-ID to canonical-ID map; reject collisions."""
    mapped = frame[["site_id"]].copy()
    mapped["site_key"] = mapped["site_id"].map(canonical_site_key)
    collisions = mapped.groupby("site_key")["site_id"].nunique()
    if (collisions > 1).any():
        keys = collisions[collisions > 1].index.tolist()
        raise ValueError(f"{source_name} has colliding site identifiers after canonical normalization: {keys}")
    return mapped


def build_site_operational_readiness(state: dict):
    """Join domains on deterministic canonical site keys, retaining original IDs."""
    import pandas as pd

    network = state["queue"].copy()
    inventory = state["inventory"]["site_readiness"].copy()
    if network["site_id"].duplicated().any() or inventory["site_id"].duplicated().any():
        raise ValueError("Site-level integration requires unique source site_id values in both datasets")

    network_map = _site_key_map(network, "network assurance")
    inventory_map = _site_key_map(inventory, "inventory readiness")
    network["site_key"] = network_map["site_key"].values
    inventory["site_key"] = inventory_map["site_key"].values

    network_columns = ["site_key", "site_id", "region", "priority_score", "priority", "recommended_action"]
    inventory_columns = ["site_key", "site_id", "nominal_site_id", "required_qty", "deployed_qty",
                         "shortfall_qty", "excess_qty", "readiness_pct"]
    network = network[network_columns].rename(columns={"site_id": "assurance_site_id"})
    inventory = inventory[inventory_columns].rename(columns={"site_id": "inventory_site_id"})
    combined = network.merge(inventory, on="site_key", how="outer",
                             validate="one_to_one", indicator=True)
    combined["site_id"] = combined["site_key"]
    combined["network_assurance_status"] = combined["_merge"].map(
        {"both": "assessed", "left_only": "assessed", "right_only": "not_assessed"}
    )
    combined["inventory_readiness_status"] = combined.apply(
        lambda row: "not_assessed" if row["_merge"] == "left_only"
        else ("ready" if row["shortfall_qty"] == 0 else "gaps"), axis=1
    )
    combined["integration_status"] = combined["_merge"].map({
        "both": "matched", "left_only": "missing_inventory_mapping",
        "right_only": "missing_network_assurance",
    })

    forecast = pd.DataFrame(state.get("rapp_advisories", []))
    if not forecast.empty:
        forecast_map = _site_key_map(forecast, "AI-RAN advisory forecast")
        forecast["site_key"] = forecast_map["site_key"].values
        if forecast.duplicated(["site_key", "cell_id"]).any():
            raise ValueError("AI-RAN advisory forecast contains duplicate site/cell candidates")
        threshold_counts = forecast.groupby("site_key")["threshold"].nunique()
        if (threshold_counts > 1).any():
            raise ValueError("AI-RAN advisory forecast has inconsistent thresholds within a site")
        forecast_summary = forecast.groupby("site_key", as_index=False).agg(
            forecast_cell_count=("cell_id", "nunique"),
            forecast_max_prb_pct=("predicted_value", "max"),
            forecast_threshold_pct=("threshold", "first"),
            forecast_source_window_end=("source_window_end", "max"),
            forecast_candidate_ids=("candidate_id", lambda values: ";".join(sorted(map(str, values)))),
            forecast_cell_ids=("cell_id", lambda values: ";".join(sorted(map(str, values)))),
        )
        forecast_summary["forecast_advisory_status"] = forecast_summary.apply(
            lambda row: "threshold_exceeded" if row["forecast_max_prb_pct"] >= row["forecast_threshold_pct"]
            else "below_threshold", axis=1
        )
        forecast_summary["forecast_approval_required"] = True
        forecast_summary["forecast_execution_enabled"] = False
        forecast_summary["forecast_model_family"] = "Ridge"
        forecast_summary["forecast_data_classification"] = "synthetic demonstration data"
        combined = combined.merge(
            forecast_summary, on="site_key", how="left", validate="one_to_one"
        )
    else:
        for column in (
            "forecast_cell_count", "forecast_max_prb_pct", "forecast_threshold_pct",
            "forecast_source_window_end", "forecast_candidate_ids", "forecast_cell_ids",
            "forecast_advisory_status", "forecast_approval_required", "forecast_execution_enabled",
            "forecast_model_family", "forecast_data_classification",
        ):
            combined[column] = None
    combined["forecast_integration_status"] = combined["forecast_cell_count"].notna().map(
        {True: "matched", False: "not_available"}
    )

    inspection = state.get("inspection_site_summary")
    if inspection is not None and not inspection.empty:
        combined = combined.merge(
            inspection, on="site_key", how="left", validate="one_to_one"
        )
    else:
        for column in (
            "inspection_site_id", "inspection_report_count", "inspection_observation_count",
            "inspection_high_observation_count", "inspection_critical_observation_count",
            "inspection_medium_observation_count", "inspection_low_observation_count",
            "inspection_last_created_at", "inspection_ids", "inspection_evidence_sha256",
            "inspection_workflow_status", "inspection_review_required",
            "inspection_execution_enabled", "inspection_data_classification",
            "inspection_source_project",
        ):
            combined[column] = None
    combined["inspection_integration_status"] = combined["inspection_report_count"].notna().map(
        {True: "matched", False: "not_available"}
    )
    combined = combined.drop(columns=["_merge", "site_key"])
    return combined.sort_values(
        ["priority_score", "readiness_pct", "site_id"],
        ascending=[False, True, True], na_position="last",
    ).reset_index(drop=True)


def configured_tokens() -> list[tuple[str, str]]:
    """Parse all API keys or fail closed; malformed and duplicate entries invalidate the set."""
    raw = os.getenv("TELECOM_API_KEYS", "")
    if not raw.strip():
        return []
    entries: list[tuple[str, str]] = []
    seen: set[str] = set()
    for item in raw.split(","):
        if ":" not in item:
            return []
        token, role = item.rsplit(":", 1)
        token, role = token.strip(), role.strip().lower()
        if (not token or len(token) > MAX_API_KEY_LENGTH
                or any(character.isspace() for character in token)
                or role not in VALID_ROLES or token in seen):
            return []
        seen.add(token)
        entries.append((token, role))
    return entries


def require_roles(*allowed_roles: str) -> Callable:
    async def dependency(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
        tokens = configured_tokens()
        if not tokens:
            raise HTTPException(status_code=503, detail="API authentication is not configured or contains invalid entries")
        supplied = credentials.credentials if credentials else ""
        matched_role = None
        for expected, role in tokens:
            if secrets.compare_digest(supplied, expected):
                matched_role = role
        if matched_role is None:
            raise HTTPException(status_code=401, detail="Valid bearer credentials are required",
                                headers={"WWW-Authenticate": "Bearer"})
        if matched_role not in allowed_roles:
            raise HTTPException(status_code=403, detail="The authenticated role is not permitted for this resource")
        request.state.actor_role = matched_role
        return matched_role
    return dependency


def csv_safe(value):
    """Neutralize spreadsheet formula prefixes, including whitespace/control bypasses."""
    if not isinstance(value, str):
        return value
    normalized = value.lstrip(" \t\r\n\ufeff\x00")
    if value[:1] in ("\t", "\r", "\n") or (normalized and normalized[0] in ("=", "+", "-", "@")):
        return "'" + value
    return value


def create_app(state_provider: Callable[[], dict] = build_demo_state) -> FastAPI:
    app = FastAPI(title="Telecom Operations Intelligence API", version="1.2.0",
        description="Read-only demonstration API over synthetic domain feeds. Advisory outputs only.",
        docs_url="/docs", redoc_url=None)
    app.state.demo_state = state_provider()

    @app.middleware("http")
    async def audit_request(request: Request, call_next):
        candidate = request.headers.get("X-Request-ID", "")
        request_id = candidate if REQUEST_ID_PATTERN.fullmatch(candidate) else str(uuid.uuid4())
        request.state.actor_role = "anonymous"
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(json.dumps({"event":"http_access","request_id":request_id,"method":request.method,
            "path":request.url.path,"status_code":response.status_code,
            "actor_role":request.state.actor_role}, separators=(",", ":")))
        return response

    @app.get("/health", tags=["system"])
    async def health():
        return {"status":"ok","service":"telecom-operations-intelligence-api"}

    @app.get("/api/v1/assurance/summary", tags=["assurance"])
    async def assurance_summary(_: str = Depends(require_roles("viewer","analyst","admin"))):
        return app.state.demo_state["summary"]

    @app.get("/api/v1/assurance/priority-queue", tags=["assurance"])
    async def priority_queue(priority: str | None = None,
        _: str = Depends(require_roles("viewer","analyst","admin"))):
        frame = app.state.demo_state["queue"]
        if priority:
            if priority.lower() not in {"routine","monitor","high","critical"}:
                raise HTTPException(status_code=400, detail="Unsupported priority filter")
            frame = frame[frame["priority"].str.lower() == priority.lower()]
        return json.loads(frame.to_json(orient="records"))

    @app.get("/api/v1/data-quality", tags=["data"])
    async def data_quality(_: str = Depends(require_roles("viewer","analyst","admin"))):
        return app.state.demo_state["quality"]



    @app.get("/api/v1/inspections/site-summary", tags=["site-inspection"])
    async def inspection_site_summary(_: str = Depends(require_roles("viewer","analyst","admin"))):
        frame = app.state.demo_state["inspection_site_summary"].copy()
        if frame.empty:
            return []
        frame["site_id"] = frame["site_key"]
        return json.loads(frame.drop(columns=["site_key"]).to_json(orient="records"))

    @app.get("/api/v1/ran/advisories", tags=["ran-forecast"])
    async def ran_advisories(_: str = Depends(require_roles("viewer","analyst","admin"))):
        return app.state.demo_state["rapp_advisory_state"]

    @app.get("/api/v1/sites/operational-readiness", tags=["site-360"])
    async def site_operational_readiness(_: str = Depends(require_roles("viewer","analyst","admin"))):
        try:
            frame = build_site_operational_readiness(app.state.demo_state)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return json.loads(frame.to_json(orient="records"))

    @app.get("/api/v1/powerbi/site-priority.csv", tags=["exports"])
    async def powerbi_export(_: str = Depends(require_roles("analyst","admin"))):
        frame = app.state.demo_state["queue"].copy()
        columns = ["site_id","region","observations","priority_score","priority","ran_risk",
                   "transport_risk","operations_risk","energy_risk","recommended_action"]
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(columns)
        for row in frame[columns].itertuples(index=False, name=None):
            writer.writerow([csv_safe(value) for value in row])
        return Response(content=output.getvalue(), media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="telecom_site_priority.csv"'})

    @app.get("/api/v1/inventory/reconciliation", tags=["inventory"])
    async def inventory_reconciliation(_: str = Depends(require_roles("viewer","analyst","admin"))):
        inventory = app.state.demo_state["inventory"]
        return json.loads(inventory["items"].to_json(orient="records"))

    @app.get("/api/v1/inventory/site-readiness", tags=["inventory"])
    async def inventory_site_readiness(_: str = Depends(require_roles("viewer","analyst","admin"))):
        inventory = app.state.demo_state["inventory"]
        return json.loads(inventory["site_readiness"].to_json(orient="records"))

    @app.get("/api/v1/inventory/data-quality", tags=["inventory"])
    async def inventory_data_quality(_: str = Depends(require_roles("viewer","analyst","admin"))):
        return app.state.demo_state["inventory"]["quality"]

    @app.get("/api/v1/powerbi/site-operational-readiness.csv", tags=["exports"])
    async def powerbi_site_operational_readiness_export(_: str = Depends(require_roles("analyst","admin"))):
        try:
            frame = build_site_operational_readiness(app.state.demo_state)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(frame.columns)
        for row in frame.itertuples(index=False, name=None):
            writer.writerow([csv_safe(value) for value in row])
        return Response(content=output.getvalue(), media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="telecom_site_operational_readiness.csv"'})

    @app.get("/api/v1/powerbi/inventory-position.csv", tags=["exports"])
    async def powerbi_inventory_export(_: str = Depends(require_roles("analyst","admin"))):
        frame = app.state.demo_state["inventory"]["items"].copy()
        columns = ["item_code","ordered_qty","delivered_qty","open_order_qty","on_hand_qty",
                   "reserved_qty","available_qty","deployed_qty","current_position_qty",
                   "delivered_not_in_current_position_qty","estimated_inventory_position_value_usd"]
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(columns)
        for row in frame[columns].itertuples(index=False, name=None):
            writer.writerow([csv_safe(value) for value in row])
        return Response(content=output.getvalue(), media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="telecom_inventory_position.csv"'})

    @app.get("/api/v1/powerbi/site-readiness.csv", tags=["exports"])
    async def powerbi_site_readiness_export(_: str = Depends(require_roles("analyst","admin"))):
        frame = app.state.demo_state["inventory"]["site_readiness"].copy()
        columns = ["site_id","nominal_site_id","required_qty","deployed_qty","shortfall_qty",
                   "excess_qty","required_item_lines","fully_ready_item_lines","readiness_pct"]
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(columns)
        for row in frame[columns].itertuples(index=False, name=None):
            writer.writerow([csv_safe(value) for value in row])
        return Response(content=output.getvalue(), media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="telecom_site_readiness.csv"'})
    return app


app = create_app()
