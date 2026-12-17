from datetime import datetime, timezone
from typing import Any
from uuid import UUID
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .config import get_settings
from .database import get_engine
from .security import require_scope

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0", description="Read-only API; no OT control routes.")
if settings.allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET"],
        allow_headers=["Authorization", "Content-Type"],
    )

@app.get("/health/live", tags=["Health"])
def liveness() -> dict[str, str]:
    return {"status": "alive"}

@app.get("/health/ready", tags=["Health"])
def readiness() -> dict[str, str]:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready"}
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc

def _authorized_company_ids(principal: dict[str, Any]) -> list[str]:
    raw_ids = principal.get("company_ids")
    if not isinstance(raw_ids, list) or not raw_ids:
        raise HTTPException(status_code=403, detail="Company-scoped token is required")
    try:
        # Reject the entire claim if any entry is malformed; never silently widen or alter scope.
        if not all(isinstance(value, str) for value in raw_ids):
            raise ValueError("company_ids must contain only strings")
        return [str(UUID(value)) for value in raw_ids]
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=403, detail="Invalid company scope claim") from exc

def _collection(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "data": rows,
        "meta": {
            "request_id": "generated-by-api-gateway",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "next_cursor": None,
            # The starter has no approved live source integration. Never imply live validation.
            "data_status": "simulated",
            "source_systems": ["orbita-postgresql"],
        },
    }

def _query(sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        with get_engine().connect() as connection:
            result = connection.execute(text(sql), params)
            return [dict(row._mapping) for row in result]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Data service unavailable") from exc

@app.get("/api/v1/companies", tags=["Organization"])
def companies(principal: dict = Depends(require_scope("org:read")), limit: int = Query(50, ge=1, le=500)):
    company_ids = _authorized_company_ids(principal)
    return _collection(_query(
        "SELECT id, code, name_fa, name_en, company_type, is_active FROM companies WHERE id = ANY(CAST(:ids AS uuid[])) ORDER BY code LIMIT :limit",
        {"ids": company_ids, "limit": limit},
    ))

@app.get("/api/v1/sites", tags=["Organization"])
def sites(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("org:read")),
    limit: int = Query(50, ge=1, le=500),
):
    company_ids = _authorized_company_ids(principal)
    if company_id:
        try:
            company_id = str(UUID(company_id))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid company_id") from exc
    if company_id and company_id not in company_ids:
        raise HTTPException(status_code=403, detail="Company outside caller scope")
    if company_id:
        rows = _query(
            "SELECT id, company_id, code, name, country_code, timezone, is_active FROM sites WHERE company_id = :company_id ORDER BY code LIMIT :limit",
            {"company_id": company_id, "limit": limit},
        )
    else:
        rows = _query(
            "SELECT id, company_id, code, name, country_code, timezone, is_active FROM sites WHERE company_id = ANY(CAST(:ids AS uuid[])) ORDER BY code LIMIT :limit",
            {"ids": company_ids, "limit": limit},
        )
    return _collection(rows)

@app.get("/api/v1/production/records", tags=["Operations"])
def production_records(
    company_id: str,
    principal: dict = Depends(require_scope("production:read")),
    limit: int = Query(50, ge=1, le=500),
):
    allowed = _authorized_company_ids(principal)
    try:
        company_id = str(UUID(company_id))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid company_id") from exc
    if company_id not in allowed:
        raise HTTPException(status_code=403, detail="Company outside caller scope")
    return _collection(_query(
        """SELECT pr.id, s.company_id, pr.unit_id, pr.product_id, pr.period_start,
                  pr.period_end, pr.quantity, pr.unit_code, pr.record_status
           FROM production_records pr
           JOIN units u ON u.id = pr.unit_id
           JOIN sites s ON s.id = u.site_id
           WHERE s.company_id = :company_id
           ORDER BY pr.period_start DESC LIMIT :limit""",
        {"company_id": company_id, "limit": limit},
    ))

@app.get("/api/v1/alerts", tags=["Operations"])
def alerts(
    principal: dict = Depends(require_scope("alerts:read")),
    severity: str | None = None,
    limit: int = Query(50, ge=1, le=500),
):
    if severity and severity not in {"info", "warning", "major", "critical"}:
        raise HTTPException(status_code=400, detail="Invalid severity")
    company_ids = _authorized_company_ids(principal)
    sql = """SELECT id, company_id, alert_code, severity, status, title, occurred_at
             FROM alerts WHERE company_id = ANY(CAST(:ids AS uuid[]))
             AND (:severity IS NULL OR severity = :severity)
             ORDER BY occurred_at DESC LIMIT :limit"""
    return _collection(_query(sql, {"ids": company_ids, "severity": severity, "limit": limit}))
