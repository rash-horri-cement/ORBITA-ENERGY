from types import SimpleNamespace
import pytest
from fastapi import HTTPException

from app import authorization
from app.authorization import normalize_company_ids

COMPANY_A = "11111111-1111-4111-8111-111111111111"
SITE_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
ISSUER = "https://issuer.test/"

class FakeResult:
    def __init__(self, rows):
        self.rows = rows
    def mappings(self):
        return self
    def all(self):
        return self.rows

class FakeConnection:
    def __init__(self, rows):
        self.rows = rows
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def execute(self, statement, params):
        assert params["issuer"] == ISSUER
        assert params["subject"] == "user-123"
        return FakeResult(self.rows)

class FakeEngine:
    def __init__(self, rows):
        self.rows = rows
    def connect(self):
        return FakeConnection(self.rows)

def principal(**overrides):
    value = {"iss": ISSUER, "sub": "user-123"}
    value.update(overrides)
    return value

def test_company_ids_are_canonicalized():
    assert normalize_company_ids([COMPANY_A.upper()]) == [COMPANY_A]

@pytest.mark.parametrize("claim", [None, [], "not-a-list", 42, [COMPANY_A, 123], ["not-a-uuid"]])
def test_invalid_company_scope_is_rejected(claim):
    with pytest.raises((ValueError, TypeError)):
        normalize_company_ids(claim)

def test_multiple_company_assignments_are_preserved():
    company_b = "22222222-2222-4222-8222-222222222222"
    assert normalize_company_ids([COMPANY_A, company_b]) == [COMPANY_A, company_b]

def test_database_company_wide_scope_is_resolved(monkeypatch):
    monkeypatch.setattr(authorization, "get_settings", lambda: SimpleNamespace(oidc_issuer=ISSUER))
    monkeypatch.setattr(authorization, "get_engine", lambda: FakeEngine([
        {"company_id": COMPANY_A, "site_id": SITE_A, "company_wide": True}
    ]))
    result = authorization.authorized_access(principal(), "production:read")
    assert result["company_ids"] == [COMPANY_A]
    assert result["site_ids"] == [SITE_A]
    assert result["company_wide_ids"] == [COMPANY_A]

def test_site_only_scope_is_not_promoted_to_company_access(monkeypatch):
    monkeypatch.setattr(authorization, "get_settings", lambda: SimpleNamespace(oidc_issuer=ISSUER))
    monkeypatch.setattr(authorization, "get_engine", lambda: FakeEngine([
        {"company_id": COMPANY_A, "site_id": SITE_A, "company_wide": False}
    ]))
    with pytest.raises(HTTPException) as error:
        authorization.authorized_company_ids(principal(), "production:read")
    assert error.value.status_code == 403

def test_wrong_issuer_is_rejected_before_database_access(monkeypatch):
    monkeypatch.setattr(authorization, "get_settings", lambda: SimpleNamespace(oidc_issuer=ISSUER))
    with pytest.raises(HTTPException) as error:
        authorization.authorized_access(principal(iss="https://attacker.invalid/"), "org:read")
    assert error.value.status_code == 403

def test_missing_database_assignment_is_denied(monkeypatch):
    monkeypatch.setattr(authorization, "get_settings", lambda: SimpleNamespace(oidc_issuer=ISSUER))
    monkeypatch.setattr(authorization, "get_engine", lambda: FakeEngine([]))
    with pytest.raises(HTTPException) as error:
        authorization.authorized_access(principal(), "org:read")
    assert error.value.status_code == 403


def test_extract_scopes_normalizes_string_and_list_claims():
    from app.security import extract_scopes
    assert extract_scopes({"scope": "production:read alerts:read"}) == {
        "production:read", "alerts:read"
    }
    assert extract_scopes({"scope": ["production:read", "alerts:read"]}) == {
        "production:read", "alerts:read"
    }


@pytest.mark.parametrize("claim", [None, 42, {"value": "production:read"}, ["production:read", 42]])
def test_extract_scopes_fails_closed_for_malformed_claims(claim):
    from app.security import extract_scopes
    assert extract_scopes({"scope": claim}) == set()


def test_scope_dependency_rejects_missing_permission():
    from app.security import require_scope
    dependency = require_scope("production:read")
    with pytest.raises(HTTPException) as error:
        dependency({"iss": ISSUER, "sub": "user-123", "scope": "alerts:read"})
    assert error.value.status_code == 403
