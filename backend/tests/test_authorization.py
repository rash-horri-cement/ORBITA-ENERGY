import pytest
from fastapi import HTTPException

from app.main import _authorized_company_ids, _collection
from app.security import extract_scopes

COMPANY_A = "11111111-1111-4111-8111-111111111111"

def test_scope_claim_string_is_split():
    assert extract_scopes({"scope": "org:read production:read"}) == {"org:read", "production:read"}

def test_scope_claim_list_is_supported():
    assert extract_scopes({"scope": ["org:read", "alerts:read"]}) == {"org:read", "alerts:read"}

@pytest.mark.parametrize("claim", [None, 42, {"org:read": True}])
def test_malformed_scope_claim_grants_nothing(claim):
    assert extract_scopes({"scope": claim}) == set()

def test_company_scope_is_canonicalized():
    assert _authorized_company_ids({"company_ids": [COMPANY_A.upper()]}) == [COMPANY_A]

@pytest.mark.parametrize("principal", [{}, {"company_ids": []}, {"company_ids": "not-a-list"}])
def test_missing_company_scope_is_denied(principal):
    with pytest.raises(HTTPException) as error:
        _authorized_company_ids(principal)
    assert error.value.status_code == 403

@pytest.mark.parametrize("claim", [["not-a-uuid"], [COMPANY_A, 123]])
def test_invalid_company_scope_entry_is_denied(claim):
    with pytest.raises(HTTPException) as error:
        _authorized_company_ids({"company_ids": claim})
    assert error.value.status_code == 403

def test_collection_is_marked_simulated_until_live_ingestion_exists():
    result = _collection([])
    assert result["meta"]["data_status"] == "simulated"
    assert result["meta"]["next_cursor"] is None
