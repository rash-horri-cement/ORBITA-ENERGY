from typing import Any
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import text
from .config import get_settings
from .database import get_engine

def normalize_company_ids(values: Any) -> list[str]:
    if not isinstance(values, list) or not values:
        raise ValueError("A non-empty company UUID list is required")
    if not all(isinstance(value, str) for value in values):
        raise ValueError("Company scope values must be strings")
    return [str(UUID(value)) for value in values]

def authorized_access(principal: dict[str, Any], permission: str) -> dict[str, list[str]]:
    subject = principal.get("sub")
    issuer = principal.get("iss")
    if not isinstance(subject, str) or not subject or issuer != get_settings().oidc_issuer:
        raise HTTPException(status_code=403, detail="Authenticated identity is not provisioned")
    sql = text("""
        SELECT DISTINCT c.id::text AS company_id, s.id::text AS site_id,
               (urs.site_id IS NULL) AS company_wide
        FROM app_users u
        JOIN user_role_scopes urs ON urs.user_id = u.id
        JOIN roles r ON r.id = urs.role_id
        JOIN role_permissions rp ON rp.role_id = r.id AND rp.permission_code = :permission
        JOIN companies c ON c.is_active = TRUE
          AND (urs.company_id = c.id OR (urs.company_id IS NULL AND urs.site_id IS NULL))
        LEFT JOIN sites s ON s.company_id = c.id AND s.is_active = TRUE
          AND (urs.site_id IS NULL OR s.id = urs.site_id)
        WHERE u.identity_provider = :issuer AND u.subject_id = :subject AND u.is_active = TRUE
          AND (urs.site_id IS NULL OR (urs.company_id = c.id AND urs.site_id = s.id))
    """)
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(sql, {
                "issuer": issuer, "subject": subject, "permission": permission
            }).mappings().all()
        company_ids = sorted({row["company_id"] for row in rows})
        site_ids = sorted({row["site_id"] for row in rows if row["site_id"]})
        company_wide_ids = sorted({row["company_id"] for row in rows if row["company_wide"]})
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Authorization service unavailable") from exc
    if not company_ids:
        raise HTTPException(status_code=403, detail="No database role or company/site assignment grants this permission")
    return {"company_ids": company_ids, "site_ids": site_ids, "company_wide_ids": company_wide_ids}

def authorized_company_ids(principal: dict[str, Any], permission: str) -> list[str]:
    """Return only company-wide assignments; site-only grants fail closed until each query is site-filtered."""
    access = authorized_access(principal, permission)
    if not access["company_wide_ids"]:
        raise HTTPException(status_code=403, detail="This endpoint currently requires company-wide scope")
    return access["company_wide_ids"]
