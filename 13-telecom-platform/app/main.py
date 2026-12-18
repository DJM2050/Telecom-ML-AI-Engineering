"""Read-only API for the synthetic telecom integration and assurance demo."""
from __future__ import annotations
import csv, io, json, logging, os, secrets, sys, uuid
from pathlib import Path
from typing import Callable
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "12-telecom-data-integration"))
sys.path.insert(0, str(REPO_ROOT / "11-integrated-network-assurance"))
from source_reconciliation import reconcile_sources
from assurance_pipeline import build_summary, prioritize_sites

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger("telecom_platform")
bearer = HTTPBearer(auto_error=False)
VALID_ROLES = {"viewer", "analyst", "admin"}

def build_demo_state() -> dict:
    sample_dir = REPO_ROOT / "12-telecom-data-integration" / "sample_data"
    paths = {name: sample_dir / f"{name}.csv" for name in ("ran", "transport", "energy", "operations")}
    canonical, quality = reconcile_sources(paths)
    queue = prioritize_sites(canonical)
    return {"canonical": canonical, "quality": quality, "queue": queue,
            "summary": build_summary(queue), "classification": "synthetic demonstration data"}

def configured_tokens() -> list[tuple[str, str]]:
    entries = []
    for item in os.getenv("TELECOM_API_KEYS", "").split(","):
        if ":" not in item:
            continue
        token, role = item.rsplit(":", 1)
        token, role = token.strip(), role.strip().lower()
        if token and role in VALID_ROLES:
            entries.append((token, role))
    return entries

def require_roles(*allowed_roles: str) -> Callable:
    async def dependency(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
        tokens = configured_tokens()
        if not tokens:
            raise HTTPException(status_code=503, detail="API authentication is not configured")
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
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value

def create_app(state_provider: Callable[[], dict] = build_demo_state) -> FastAPI:
    app = FastAPI(title="Telecom Operations Intelligence API", version="1.0.0",
        description="Read-only demonstration API over synthetic domain feeds. Advisory outputs only.",
        docs_url="/docs", redoc_url=None)
    app.state.demo_state = state_provider()

    @app.middleware("http")
    async def audit_request(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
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
    return app

app = create_app()
