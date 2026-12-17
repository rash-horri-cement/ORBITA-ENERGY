import pytest
from app.authorization import normalize_company_ids

COMPANY_A = "11111111-1111-4111-8111-111111111111"

def test_company_ids_are_canonicalized():
    assert normalize_company_ids([COMPANY_A.upper()]) == [COMPANY_A]

@pytest.mark.parametrize("claim", [None, [], "not-a-list", 42, [COMPANY_A, 123], ["not-a-uuid"]])
def test_invalid_company_scope_is_rejected(claim):
    with pytest.raises((ValueError, TypeError)):
        normalize_company_ids(claim)

def test_multiple_company_assignments_are_preserved():
    company_b = "22222222-2222-4222-8222-222222222222"
    assert normalize_company_ids([COMPANY_A, company_b]) == [COMPANY_A, company_b]
