"""HTTP-level API tests with the identity provider and data store isolated."""
from fastapi.testclient import TestClient

from app import main
from app.security import current_principal

COMPANY = "11111111-1111-4111-8111-111111111111"
SITE = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"


def make_client(monkeypatch, access):
    principal = {
        "iss": "https://issuer.test/",
        "sub": "integration-user",
        "scope": "production:read projects:read",
    }
    main.app.dependency_overrides[current_principal] = lambda: principal
    monkeypatch.setattr(main, "authorized_access", lambda *_: access)
    monkeypatch.setattr(main, "_query", lambda sql, params: [])
    return TestClient(main.app)


def teardown_function():
    main.app.dependency_overrides.clear()


def test_http_production_route_returns_scoped_collection(monkeypatch):
    client = make_client(monkeypatch, {
        "company_ids": [COMPANY],
        "site_ids": [SITE],
        "company_wide_ids": [],
    })
    response = client.get("/api/v1/production/records")
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"] == []
    assert payload["meta"]["data_status"] == "simulated"
    assert payload["meta"]["request_id"]


def test_http_projects_route_denies_site_only_assignment(monkeypatch):
    client = make_client(monkeypatch, {
        "company_ids": [COMPANY],
        "site_ids": [SITE],
        "company_wide_ids": [],
    })
    response = client.get("/api/v1/projects")
    assert response.status_code == 403
    assert response.json()["detail"] == "This resource requires company-wide scope"


def test_http_production_route_rejects_company_outside_scope(monkeypatch):
    client = make_client(monkeypatch, {
        "company_ids": [COMPANY],
        "site_ids": [SITE],
        "company_wide_ids": [],
    })
    response = client.get(
        "/api/v1/production/records",
        params={"company_id": "22222222-2222-4222-8222-222222222222"},
    )
    assert response.status_code == 403
