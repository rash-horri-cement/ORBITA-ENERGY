from datetime import datetime, timezone
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .authorization import authorized_access
from .config import get_settings
from .database import get_engine
from .security import require_scope

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.2.0", description="Read-only API; no OT control routes.")
if settings.allowed_origins:
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.allowed_origins,
        allow_credentials=False, allow_methods=["GET"],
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


def _collection(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "data": rows,
        "meta": {
            "request_id": str(uuid4()),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "next_cursor": None,
            "data_status": "simulated",
            "source_systems": ["orbita-postgresql"],
        },
    }


def _query(sql: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        with get_engine().connect() as connection:
            return [dict(row._mapping) for row in connection.execute(text(sql), params)]
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Data service unavailable") from exc


def _scope(
    principal: dict[str, Any], permission: str, requested_company_id: str | None = None
) -> dict[str, Any]:
    access = authorized_access(principal, permission)
    selected = None
    if requested_company_id is not None:
        try:
            selected = str(UUID(requested_company_id))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid company_id") from exc
        if selected not in access["company_ids"]:
            raise HTTPException(status_code=403, detail="Company outside caller's database role scope")
    return {
        "company_ids": access["company_ids"],
        "site_ids": access["site_ids"],
        "company_wide_ids": access["company_wide_ids"],
        "selected": selected,
    }


def _site_params(scope: dict[str, Any], limit: int, **extra: Any) -> dict[str, Any]:
    return {
        "site_ids": scope["site_ids"],
        "wide_ids": scope["company_wide_ids"],
        "selected": scope["selected"],
        "limit": limit,
        **extra,
    }


def _company_params(scope: dict[str, Any], limit: int, **extra: Any) -> dict[str, Any]:
    # Company-level entities have no site key; site-only grants cannot read them.
    if not scope["company_wide_ids"]:
        raise HTTPException(status_code=403, detail="This resource requires company-wide scope")
    if scope["selected"] is not None and scope["selected"] not in scope["company_wide_ids"]:
        raise HTTPException(status_code=403, detail="Company-wide scope is required for this resource")
    return {
        "wide_ids": scope["company_wide_ids"],
        "selected": scope["selected"],
        "limit": limit,
        **extra,
    }


@app.get("/api/v1/companies", tags=["Organization"])
def companies(
    principal: dict = Depends(require_scope("org:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "org:read")
    return _collection(_query(
        """SELECT id, code, name_fa, name_en, company_type, is_active
        FROM companies WHERE id=ANY(CAST(:ids AS uuid[]))
        ORDER BY code LIMIT :limit""",
        {"ids": scope["company_ids"], "limit": limit},
    ))


@app.get("/api/v1/sites", tags=["Organization"])
def sites(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("org:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "org:read", company_id)
    params = _site_params(scope, limit)
    return _collection(_query(
        """SELECT id,company_id,code,name,country_code,timezone,is_active FROM sites
        WHERE (id=ANY(CAST(:site_ids AS uuid[])) OR company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY code LIMIT :limit""",
        params,
    ))


@app.get("/api/v1/production/records", tags=["Operations"])
def production_records(
    company_id: str | None = None,
    from_ts: Annotated[datetime | None, Query(alias="from")] = None,
    to_ts: Annotated[datetime | None, Query(alias="to")] = None,
    principal: dict = Depends(require_scope("production:read")),
    limit: int = Query(50, ge=1, le=500),
):
    if from_ts and to_ts and from_ts > to_ts:
        raise HTTPException(status_code=400, detail="'from' must be earlier than or equal to 'to'")
    scope = _scope(principal, "production:read", company_id)
    return _collection(_query(
        """SELECT pr.id,s.company_id,s.id AS site_id,pr.unit_id,pr.product_id,
        pr.period_start,pr.period_end,pr.quantity,pr.unit_code,pr.record_status
        FROM production_records pr JOIN units u ON u.id=pr.unit_id
        JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        AND (CAST(:from_ts AS timestamptz) IS NULL OR pr.period_start >= CAST(:from_ts AS timestamptz))
        AND (CAST(:to_ts AS timestamptz) IS NULL OR pr.period_end <= CAST(:to_ts AS timestamptz))
        ORDER BY pr.period_start DESC LIMIT :limit""",
        _site_params(scope, limit, from_ts=from_ts, to_ts=to_ts),
    ))


@app.get("/api/v1/quality/results", tags=["Quality"])
def quality_results(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("quality:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "quality:read", company_id)
    return _collection(_query(
        """SELECT qr.id,s.company_id,s.id AS site_id,qr.production_record_id,qr.parameter_code,
        qr.parameter_name,qr.numeric_value,qr.text_value,qr.unit_code,qr.result_status,qr.sampled_at
        FROM quality_results qr JOIN production_records pr ON pr.id=qr.production_record_id
        JOIN units u ON u.id=pr.unit_id JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY qr.sampled_at DESC LIMIT :limit""",
        _site_params(scope, limit),
    ))


@app.get("/api/v1/assets", tags=["Assets"])
def assets(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("assets:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "assets:read", company_id)
    return _collection(_query(
        """SELECT a.id,s.company_id,s.id AS site_id,u.id AS unit_id,a.asset_tag,a.name,
        a.asset_class,a.criticality,a.status FROM assets a
        JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY a.criticality DESC,a.asset_tag LIMIT :limit""",
        _site_params(scope, limit),
    ))


@app.get("/api/v1/assets/fmea", tags=["Assets"])
def asset_fmea(company_id: str | None = None, asset_id: UUID | None = None,
    action_status: str | None = None,
    principal: dict = Depends(require_scope("assets:read")),
    limit: int = Query(50, ge=1, le=500)):
    if action_status and action_status not in {"identified","planned","in_progress","implemented","verified","accepted"}:
        raise HTTPException(status_code=400, detail="Invalid action_status")
    scope = _scope(principal, "assets:read", company_id)
    return _collection(_query(
        """SELECT f.id,f.fmea_code,s.company_id,s.id AS site_id,u.id AS unit_id,
        f.asset_id,a.asset_tag,a.name AS asset_name,f.failure_mode,f.failure_effect,
        f.potential_cause,f.existing_controls,f.severity,f.occurrence,f.detection,f.rpn,
        f.recommended_action,f.owner_role,f.target_date,f.action_status,
        f.residual_severity,f.residual_occurrence,f.residual_detection,f.residual_rpn,
        f.approved_by,f.record_status,f.source_system
        FROM asset_fmea f JOIN assets a ON a.id=f.asset_id
        JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        AND (CAST(:asset_id AS uuid) IS NULL OR f.asset_id=CAST(:asset_id AS uuid))
        AND (CAST(:action_status AS text) IS NULL OR f.action_status=:action_status)
        AND f.record_status='validated'
        ORDER BY f.rpn DESC,f.target_date NULLS LAST LIMIT :limit""",
        _site_params(scope,limit,asset_id=asset_id,action_status=action_status),
    ))


@app.get("/api/v1/assets/reliability/analysis", tags=["Assets"])
def asset_reliability_analysis(
    company_id: str | None = None,
    since_days: int = Query(90, ge=7, le=365),
    limit: int = Query(25, ge=1, le=100),
    principal: dict = Depends(require_scope("assets:read")),
):
    """Read-only screening analysis; its index is not a formal safety risk assessment."""
    scope = _scope(principal, "assets:read", company_id)
    return _collection(_query(
        """WITH event_rollup AS (
            SELECT fe.asset_id,
              COUNT(*) FILTER (WHERE fe.record_status='validated') AS failure_count,
              COUNT(*) FILTER (WHERE fe.record_status='validated' AND fe.failure_status NOT IN ('verified','closed')) AS open_failure_count,
              COUNT(*) FILTER (WHERE fe.record_status='validated' AND fe.severity='critical') AS critical_failure_count,
              COALESCE(SUM(EXTRACT(EPOCH FROM (fe.downtime_end-fe.downtime_start))/3600)
                FILTER (WHERE fe.record_status='validated' AND fe.downtime_start IS NOT NULL AND fe.downtime_end IS NOT NULL),0) AS downtime_hours,
              MAX(fe.detected_at) FILTER (WHERE fe.record_status='validated') AS last_failure_at
            FROM failure_events fe
            WHERE fe.detected_at >= now() - make_interval(days => :since_days)
            GROUP BY fe.asset_id
        )
        SELECT a.id AS asset_id,a.asset_tag,a.name AS asset_name,a.criticality,a.status,
          s.company_id,s.id AS site_id,u.id AS unit_id,
          COALESCE(er.failure_count,0) AS failure_count,
          COALESCE(er.open_failure_count,0) AS open_failure_count,
          COALESCE(er.critical_failure_count,0) AS critical_failure_count,
          ROUND(COALESCE(er.downtime_hours,0)::numeric,2) AS downtime_hours,
          er.last_failure_at,
          CASE a.criticality WHEN 'critical' THEN 4 WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END AS criticality_weight,
          ROUND((
            CASE a.criticality WHEN 'critical' THEN 4 WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END
            * (1 + COALESCE(er.failure_count,0)
                 + COALESCE(er.downtime_hours,0)/8.0
                 + COALESCE(er.critical_failure_count,0)*2)
          )::numeric,2) AS screening_index
        FROM assets a JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        LEFT JOIN event_rollup er ON er.asset_id=a.id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
          AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY screening_index DESC, a.asset_tag
        LIMIT :limit""",
        _site_params(scope, limit, since_days=since_days),
    ))


@app.get("/api/v1/assets/failures", tags=["Assets"])
def asset_failures(
    company_id: str | None = None,
    failure_status: str | None = None,
    severity: str | None = None,
    asset_id: UUID | None = None,
    principal: dict = Depends(require_scope("assets:read")),
    limit: int = Query(50, ge=1, le=500),
):
    if failure_status and failure_status not in {"open", "contained", "repaired", "verified", "closed"}:
        raise HTTPException(status_code=400, detail="Invalid failure_status")
    if severity and severity not in {"low", "medium", "high", "critical"}:
        raise HTTPException(status_code=400, detail="Invalid severity")
    scope = _scope(principal, "assets:read", company_id)
    return _collection(_query(
        """SELECT fe.id,s.company_id,s.id AS site_id,u.id AS unit_id,fe.asset_id,
        a.asset_tag,a.name AS asset_name,fe.work_order_id,fe.failure_code,fe.failure_mode,
        fe.failure_class,fe.severity,fe.failure_status,fe.detected_at,fe.downtime_start,
        fe.downtime_end,fe.production_impact,fe.impact_unit,fe.root_cause_category,
        fe.corrective_action,fe.record_status,fe.source_system
        FROM failure_events fe JOIN assets a ON a.id=fe.asset_id
        JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        AND (CAST(:failure_status AS text) IS NULL OR fe.failure_status=:failure_status)
        AND (CAST(:severity AS text) IS NULL OR fe.severity=:severity)
        AND (CAST(:asset_id AS uuid) IS NULL OR fe.asset_id=CAST(:asset_id AS uuid))
        ORDER BY fe.detected_at DESC LIMIT :limit""",
        _site_params(scope, limit, failure_status=failure_status, severity=severity, asset_id=asset_id),
    ))


@app.get("/api/v1/energy/readings", tags=["Energy"])
def energy_readings(
    company_id: str | None = None,
    from_ts: Annotated[datetime | None, Query(alias="from")] = None,
    to_ts: Annotated[datetime | None, Query(alias="to")] = None,
    principal: dict = Depends(require_scope("energy:read")),
    limit: int = Query(50, ge=1, le=500),
):
    if from_ts and to_ts and from_ts > to_ts:
        raise HTTPException(status_code=400, detail="'from' must be earlier than or equal to 'to'")
    scope = _scope(principal, "energy:read", company_id)
    return _collection(_query(
        """SELECT er.id,s.company_id,s.id AS site_id,er.unit_id,er.asset_id,er.carrier_code,
        er.period_start,er.period_end,er.consumption,er.unit_code,er.quality_code
        FROM energy_readings er JOIN units u ON u.id=er.unit_id
        JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        AND (CAST(:from_ts AS timestamptz) IS NULL OR er.period_start >= CAST(:from_ts AS timestamptz))
        AND (CAST(:to_ts AS timestamptz) IS NULL OR er.period_end <= CAST(:to_ts AS timestamptz))
        ORDER BY er.period_start DESC LIMIT :limit""",
        _site_params(scope, limit, from_ts=from_ts, to_ts=to_ts),
    ))


@app.get("/api/v1/maintenance/plans", tags=["Maintenance"])
def maintenance_plans(company_id: str | None = None, asset_id: UUID | None = None,
    priority: str | None = None, due_state: str | None = None,
    principal: dict = Depends(require_scope("maintenance:read")),
    limit: int = Query(50, ge=1, le=500)):
    if priority and priority not in {"low", "medium", "high", "critical"}:
        raise HTTPException(status_code=400, detail="Invalid priority")
    if due_state and due_state not in {"future", "due", "overdue", "unscheduled"}:
        raise HTTPException(status_code=400, detail="Invalid due_state")
    scope = _scope(principal, "maintenance:read", company_id)
    return _collection(_query(
        """SELECT mp.id,mp.plan_code,s.company_id,s.id AS site_id,u.id AS unit_id,
        a.id AS asset_id,a.asset_tag,a.name AS asset_name,a.criticality,
        mp.strategy,mp.interval_days,mp.interval_operating_hours,mp.last_completed_at,
        mp.next_due_at,mp.grace_days,mp.priority,mp.task_description,mp.owner_role,mp.is_active,
        CASE WHEN mp.next_due_at IS NULL THEN 'unscheduled'
             WHEN mp.next_due_at + make_interval(days => mp.grace_days) < now() THEN 'overdue'
             WHEN mp.next_due_at < now() THEN 'due' ELSE 'future' END AS due_state
        FROM maintenance_plans mp JOIN assets a ON a.id=mp.asset_id
        JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        AND (CAST(:asset_id AS uuid) IS NULL OR mp.asset_id=CAST(:asset_id AS uuid))
        AND (CAST(:priority AS text) IS NULL OR mp.priority=:priority)
        AND (CAST(:due_state AS text) IS NULL OR
          (CASE WHEN mp.next_due_at IS NULL THEN 'unscheduled'
                WHEN mp.next_due_at + make_interval(days => mp.grace_days) < now() THEN 'overdue'
                WHEN mp.next_due_at < now() THEN 'due' ELSE 'future' END)=:due_state)
        AND mp.is_active=true ORDER BY mp.next_due_at NULLS LAST LIMIT :limit""",
        _site_params(scope, limit, asset_id=asset_id, priority=priority, due_state=due_state),
    ))


@app.get("/api/v1/maintenance/work-orders", tags=["Maintenance"])
def work_orders(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("maintenance:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "maintenance:read", company_id)
    return _collection(_query(
        """SELECT wo.id,s.company_id,s.id AS site_id,wo.asset_id,wo.work_order_code,
        wo.work_type,wo.priority,wo.status,wo.planned_start,wo.actual_start,wo.completed_at,wo.description
        FROM work_orders wo JOIN assets a ON a.id=wo.asset_id
        JOIN units u ON u.id=a.unit_id JOIN sites s ON s.id=u.site_id
        WHERE (s.id=ANY(CAST(:site_ids AS uuid[])) OR s.company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR s.company_id=CAST(:selected AS uuid))
        ORDER BY wo.planned_start DESC NULLS LAST LIMIT :limit""",
        _site_params(scope, limit),
    ))


@app.get("/api/v1/projects", tags=["Projects"])
def projects(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("projects:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "projects:read", company_id)
    return _collection(_query(
        """SELECT id,company_id,project_code,name,status,planned_progress,actual_progress,
        planned_start,planned_finish,owner_role FROM projects
        WHERE company_id=ANY(CAST(:wide_ids AS uuid[]))
        AND (CAST(:selected AS uuid) IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY planned_finish NULLS LAST LIMIT :limit""",
        _company_params(scope, limit),
    ))


@app.get("/api/v1/shipments", tags=["Commerce"])
def shipments(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("commerce:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "commerce:read", company_id)
    return _collection(_query(
        """SELECT id,company_id,shipment_code,product_id,destination_country,quantity,
        unit_code,incoterm,planned_departure,actual_departure,status FROM shipments
        WHERE company_id=ANY(CAST(:wide_ids AS uuid[]))
        AND (CAST(:selected AS uuid) IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY planned_departure DESC NULLS LAST LIMIT :limit""",
        _company_params(scope, limit),
    ))


@app.get("/api/v1/alerts", tags=["Alerts"])
def alerts(
    company_id: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    principal: dict = Depends(require_scope("alerts:read")),
    limit: int = Query(50, ge=1, le=500),
):
    if severity and severity not in {"info", "warning", "major", "critical"}:
        raise HTTPException(status_code=400, detail="Invalid severity")
    if status and status not in {"open", "acknowledged", "resolved", "closed"}:
        raise HTTPException(status_code=400, detail="Invalid status")
    scope = _scope(principal, "alerts:read", company_id)
    return _collection(_query(
        """SELECT id,company_id,site_id,unit_id,asset_id,alert_code,severity,status,title,occurred_at,
        owner_role,due_at,action_status,acknowledged_by,resolution_note,closed_by,escalation_level,updated_at
        FROM alerts WHERE
        ((site_id=ANY(CAST(:site_ids AS uuid[]))) OR company_id=ANY(CAST(:wide_ids AS uuid[])))
        AND (CAST(:selected AS uuid) IS NULL OR company_id=CAST(:selected AS uuid))
        AND (CAST(:severity AS text) IS NULL OR severity=:severity)
        AND (CAST(:status AS text) IS NULL OR status=:status)
        ORDER BY occurred_at DESC LIMIT :limit""",
        _site_params(scope, limit, severity=severity, status=status),
    ))


@app.get("/api/v1/kpis/observations", tags=["KPIs"])
def kpi_observations(
    kpi_code: str,
    company_id: str | None = None,
    from_ts: Annotated[datetime | None, Query(alias="from")] = None,
    to_ts: Annotated[datetime | None, Query(alias="to")] = None,
    principal: dict = Depends(require_scope("kpis:read")),
    limit: int = Query(50, ge=1, le=500),
):
    if from_ts and to_ts and from_ts > to_ts:
        raise HTTPException(status_code=400, detail="'from' must be earlier than or equal to 'to'")
    scope = _scope(principal, "kpis:read", company_id)
    return _collection(_query(
        """SELECT id,company_id,site_id,unit_id,kpi_code,period_start,period_end,
        actual_value,target_value,unit_code,calculation_version,quality_code
        FROM kpi_observations WHERE
        ((site_id=ANY(CAST(:site_ids AS uuid[]))) OR
         (site_id IS NULL AND company_id=ANY(CAST(:wide_ids AS uuid[]))))
        AND (CAST(:selected AS uuid) IS NULL OR company_id=CAST(:selected AS uuid))
        AND kpi_code=:kpi_code
        AND (CAST(:from_ts AS timestamptz) IS NULL OR period_start >= CAST(:from_ts AS timestamptz))
        AND (CAST(:to_ts AS timestamptz) IS NULL OR period_end <= CAST(:to_ts AS timestamptz))
        ORDER BY period_start DESC LIMIT :limit""",
        _site_params(scope, limit, kpi_code=kpi_code, from_ts=from_ts, to_ts=to_ts),
    ))


@app.get("/api/v1/workforce/summary", tags=["People"])
def workforce_summary(
    company_id: str | None = None,
    principal: dict = Depends(require_scope("people:read")),
    limit: int = Query(50, ge=1, le=500),
):
    scope = _scope(principal, "people:read", company_id)
    return _collection(_query(
        """SELECT id,company_id,site_id,period_start,period_end,function_code,
        planned_headcount,present_headcount,open_requests FROM workforce_observations
        WHERE ((site_id=ANY(CAST(:site_ids AS uuid[]))) OR
        (site_id IS NULL AND company_id=ANY(CAST(:wide_ids AS uuid[]))))
        AND (CAST(:selected AS uuid) IS NULL OR company_id=CAST(:selected AS uuid))
        ORDER BY period_start DESC LIMIT :limit""",
        _site_params(scope, limit),
    ))
