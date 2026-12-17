from datetime import datetime, timezone
from typing import Any
from uuid import uuid4
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .authorization import authorized_company_ids
from .config import get_settings
from .database import get_engine
from .security import require_scope

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.1.0", description="Read-only API; no OT control routes.")
if settings.allowed_origins:
    app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
        allow_credentials=False, allow_methods=["GET"], allow_headers=["Authorization", "Content-Type"])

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

def _collection(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {"data": rows, "meta": {"request_id": str(uuid4()),
        "generated_at": datetime.now(timezone.utc).isoformat(), "next_cursor": None,
        "data_status": "simulated", "source_systems": ["orbita-postgresql"]}}

def _query(sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        with get_engine().connect() as connection:
            return [dict(row._mapping) for row in connection.execute(text(sql), params)]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Data service unavailable") from exc

def _scope(principal: dict[str, Any], permission: str, requested_company_id: str | None = None) -> tuple[list[str], str | None]:
    ids = authorized_company_ids(principal, permission)
    if requested_company_id is None:
        return ids, None
    from uuid import UUID
    try:
        selected = str(UUID(requested_company_id))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid company_id") from exc
    if selected not in ids:
        raise HTTPException(status_code=403, detail="Company outside caller's database role scope")
    return ids, selected

@app.get("/api/v1/companies", tags=["Organization"])
def companies(principal: dict = Depends(require_scope("org:read")), limit: int = Query(50, ge=1, le=500)):
    ids, _ = _scope(principal, "org:read")
    return _collection(_query("SELECT id, code, name_fa, name_en, company_type, is_active FROM companies WHERE id=ANY(CAST(:ids AS uuid[])) ORDER BY code LIMIT :limit", {"ids":ids,"limit":limit}))

@app.get("/api/v1/sites", tags=["Organization"])
def sites(company_id: str | None = None, principal: dict = Depends(require_scope("org:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "org:read", company_id)
    return _collection(_query("""SELECT id,company_id,code,name,country_code,timezone,is_active FROM sites
        WHERE company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY code LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/production/records", tags=["Operations"])
def production_records(company_id: str | None = None, principal: dict = Depends(require_scope("production:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "production:read", company_id)
    return _collection(_query("""SELECT pr.id,s.company_id,pr.unit_id,pr.product_id,pr.period_start,pr.period_end,pr.quantity,pr.unit_code,pr.record_status
        FROM production_records pr JOIN units u ON u.id=pr.unit_id JOIN sites s ON s.id=u.site_id
        WHERE s.company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY pr.period_start DESC LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/quality/results", tags=["Quality"])
def quality_results(company_id: str | None = None, principal: dict = Depends(require_scope("quality:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "quality:read", company_id)
    return _collection(_query("""SELECT qr.id,s.company_id,qr.production_record_id,qr.parameter_code,qr.parameter_name,qr.numeric_value,qr.text_value,qr.unit_code,qr.result_status,qr.sampled_at
        FROM quality_results qr JOIN production_records pr ON pr.id=qr.production_record_id JOIN units u ON u.id=pr.unit_id JOIN sites s ON s.id=u.site_id
        WHERE s.company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY qr.sampled_at DESC LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/assets", tags=["Assets"])
def assets(company_id: str | None = None, principal: dict = Depends(require_scope("assets:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "assets:read", company_id)
    return _collection(_query("""SELECT a.id,s.company_id,s.id AS site_id,u.id AS unit_id,a.asset_tag,a.name,a.asset_class,a.criticality,a.status
        FROM assets a JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE s.company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY a.criticality DESC,a.asset_tag LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/energy/readings", tags=["Energy"])
def energy_readings(company_id: str | None = None, principal: dict = Depends(require_scope("energy:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "energy:read", company_id)
    return _collection(_query("""SELECT er.id,s.company_id,er.unit_id,er.asset_id,er.carrier_code,er.period_start,er.period_end,er.consumption,er.unit_code,er.quality_code
        FROM energy_readings er JOIN units u ON u.id=er.unit_id JOIN sites s ON s.id=u.site_id
        WHERE s.company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY er.period_start DESC LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/maintenance/work-orders", tags=["Maintenance"])
def work_orders(company_id: str | None = None, principal: dict = Depends(require_scope("maintenance:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "maintenance:read", company_id)
    return _collection(_query("""SELECT wo.id,s.company_id,wo.asset_id,wo.work_order_code,wo.work_type,wo.priority,wo.status,wo.planned_start,wo.actual_start,wo.completed_at,wo.description
        FROM work_orders wo JOIN assets a ON a.id=wo.asset_id JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE s.company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY wo.planned_start DESC NULLS LAST LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/projects", tags=["Projects"])
def projects(company_id: str | None = None, principal: dict = Depends(require_scope("projects:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "projects:read", company_id)
    return _collection(_query("""SELECT id,company_id,project_code,name,status,planned_progress,actual_progress,planned_start,planned_finish,owner_role
        FROM projects WHERE company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY planned_finish NULLS LAST LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/shipments", tags=["Commerce"])
def shipments(company_id: str | None = None, principal: dict = Depends(require_scope("commerce:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "commerce:read", company_id)
    return _collection(_query("""SELECT id,company_id,shipment_code,product_id,destination_country,quantity,unit_code,incoterm,planned_departure,actual_departure,status
        FROM shipments WHERE company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY planned_departure DESC NULLS LAST LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))

@app.get("/api/v1/alerts", tags=["Alerts"])
def alerts(company_id: str | None = None, severity: str | None = None, status: str | None = None,
           principal: dict = Depends(require_scope("alerts:read")), limit: int = Query(50, ge=1, le=500)):
    if severity and severity not in {"info","warning","major","critical"}: raise HTTPException(status_code=400,detail="Invalid severity")
    if status and status not in {"open","acknowledged","resolved","closed"}: raise HTTPException(status_code=400,detail="Invalid status")
    ids, selected = _scope(principal, "alerts:read", company_id)
    return _collection(_query("""SELECT id,company_id,site_id,unit_id,asset_id,alert_code,severity,status,title,occurred_at
        FROM alerts WHERE company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR company_id=CAST(:selected AS uuid))
        AND (:severity IS NULL OR severity=:severity) AND (:status IS NULL OR status=:status)
        ORDER BY occurred_at DESC LIMIT :limit""", {"ids":ids,"selected":selected,"severity":severity,"status":status,"limit":limit}))

@app.get("/api/v1/kpis/observations", tags=["KPIs"])
def kpi_observations(kpi_code: str, company_id: str | None = None, principal: dict = Depends(require_scope("kpis:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "kpis:read", company_id)
    return _collection(_query("""SELECT id,company_id,site_id,unit_id,kpi_code,period_start,period_end,actual_value,target_value,unit_code,calculation_version,quality_code
        FROM kpi_observations WHERE company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR company_id=CAST(:selected AS uuid))
        AND kpi_code=:kpi_code ORDER BY period_start DESC LIMIT :limit""", {"ids":ids,"selected":selected,"kpi_code":kpi_code,"limit":limit}))

@app.get("/api/v1/workforce/summary", tags=["People"])
def workforce_summary(company_id: str | None = None, principal: dict = Depends(require_scope("people:read")), limit: int = Query(50, ge=1, le=500)):
    ids, selected = _scope(principal, "people:read", company_id)
    return _collection(_query("""SELECT id,company_id,site_id,period_start,period_end,function_code,planned_headcount,present_headcount,open_requests
        FROM workforce_observations WHERE company_id=ANY(CAST(:ids AS uuid[])) AND (:selected IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY period_start DESC LIMIT :limit""", {"ids":ids,"selected":selected,"limit":limit}))
