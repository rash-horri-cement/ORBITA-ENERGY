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

def authorized_company_ids(principal: dict[str, Any], permission: str) -> list[str]:
    subject = principal.get("sub")
    issuer = principal.get("iss")
    if not isinstance(subject, str) or not subject or issuer != get_settings().oidc_issuer:
        raise HTTPException(status_code=403, detail="Authenticated identity is not provisioned")
    sql = text("""
        SELECT DISTINCT c.id::text AS company_id
        FROM companies c
        JOIN user_role_scopes urs
          ON (urs.company_id = c.id OR (urs.company_id IS NULL AND urs.site_id IS NULL)
              OR urs.site_id IN (SELECT s2.id FROM sites s2 WHERE s2.company_id = c.id))
        JOIN app_users u ON u.id = urs.user_id AND u.is_active = TRUE
        JOIN roles r ON r.id = urs.role_id
        JOIN role_permissions rp ON rp.role_id = r.id AND rp.permission_code = :permission
        WHERE u.identity_provider = :issuer AND u.subject_id = :subject
          AND c.is_active = TRUE
    """)
    try:
        with get_engine().connect() as connection:
            rows = connection.execute(sql, {
                "issuer": issuer, "subject": subject, "permission": permission
            }).mappings().all()
        ids = [row["company_id"] for row in rows]
    except Exception as exc:
        # Fail closed: never fall back to token-provided company lists.
        raise HTTPException(status_code=503, detail="Authorization service unavailable") from exc
    if not ids:
        raise HTTPException(status_code=403, detail="No database role or company/site assignment grants this permission")
    return ids
