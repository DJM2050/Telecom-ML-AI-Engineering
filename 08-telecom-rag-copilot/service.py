"""Read-only FastAPI retrieval endpoint with bearer authentication and group ACLs."""
from __future__ import annotations
import logging, os
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from rag_copilot import TelecomKnowledgeBase, load_documents

logger = logging.getLogger("telecom_rag.audit")
bearer = HTTPBearer(auto_error=False)


class QueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


def parse_api_keys(raw: str) -> dict[str, set[str]]:
    """Format: token:group1,group2;another-token:group."""
    parsed = {}
    for entry in raw.split(";"):
        if not entry.strip():
            continue
        if ":" not in entry:
            raise ValueError("Each API key entry must use token:group[,group]")
        token, groups = entry.split(":", 1)
        group_set = {g.strip() for g in groups.split(",") if g.strip()}
        if not token.strip() or not group_set:
            raise ValueError("API key and at least one access group are required")
        parsed[token.strip()] = group_set
    return parsed


def create_app(kb: TelecomKnowledgeBase | None = None,
               api_keys: dict[str, set[str]] | None = None) -> FastAPI:
    if kb is None:
        base = os.path.dirname(__file__)
        kb = TelecomKnowledgeBase(load_documents(os.path.join(base, "knowledge_base/sample_runbooks.jsonl")))
    if api_keys is None:
        api_keys = parse_api_keys(os.getenv("TELECOM_RAG_API_KEYS", ""))
    app = FastAPI(title="Telecom RAG Retrieval API", version="1.0.0",
                  description="Read-only hybrid retrieval; no LLM or network-control capability.")

    def principal(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> set[str]:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(status_code=401, detail="Bearer authentication required")
        groups = api_keys.get(credentials.credentials)
        if groups is None:
            raise HTTPException(status_code=403, detail="Invalid API credential")
        return groups

    @app.get("/health")
    def health():
        return {"status": "ok", "mode": "read_only_retrieval"}

    @app.post("/v1/query")
    def query(request: QueryRequest, groups: set[str] = Depends(principal)):
        result = kb.answer(request.query, groups, top_k=request.top_k)
        logger.info("rag_query groups=%s query_length=%d hits=%d abstained=%s",
                    ",".join(sorted(groups)), len(request.query), len(result["citations"]),
                    result["abstained"])
        return result

    return app


app = create_app()
