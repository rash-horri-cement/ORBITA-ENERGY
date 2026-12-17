from fastapi import HTTPException
import pytest

from app import main

COMPANY_A = "11111111-1111-4111-8111-111111111111"
COMPANY_B = "22222222-2222-4222-8222-222222222222"
SITE_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
SITE_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
SITE_OTHER_COMPANY = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"


def principal():
    return {"iss": "https://issuer.test/", "sub": "site-user"}


def test_site_user_query_is_restricted_to_assigned_site(monkeypatch):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A],
        "site_ids": [SITE_A],
        "company_wide_ids": [],
    })
    def fake_query(sql, params):
        captured["sql"] = sql
        captured["params"] = params
        return []
    monkeypatch.setattr(main, "_query", fake_query)

    main.production_records(company_id=COMPANY_A, principal=principal(), limit=25)

    assert captured["params"]["site_ids"] == [SITE_A]
    assert captured["params"]["wide_ids"] == []
    assert captured["params"]["selected"] == COMPANY_A
    assert "s.id=ANY(CAST(:site_ids AS uuid[]))" in captured["sql"]
    assert SITE_B not in captured["params"]["site_ids"]
    assert SITE_OTHER_COMPANY not in captured["params"]["site_ids"]


def test_site_user_cannot_select_an_unassigned_company(monkeypatch):
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A],
        "site_ids": [SITE_A],
        "company_wide_ids": [],
    })
    with pytest.raises(HTTPException) as error:
        main.production_records(company_id=COMPANY_B, principal=principal(), limit=25)
    assert error.value.status_code == 403


def test_site_user_is_denied_company_level_project_data(monkeypatch):
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A],
        "site_ids": [SITE_A],
        "company_wide_ids": [],
    })
    with pytest.raises(HTTPException) as error:
        main.projects(company_id=COMPANY_A, principal=principal(), limit=25)
    assert error.value.status_code == 403


def test_company_user_can_read_company_level_data(monkeypatch):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A],
        "site_ids": [SITE_A, SITE_B],
        "company_wide_ids": [COMPANY_A],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(params) or [])
    main.projects(company_id=COMPANY_A, principal=principal(), limit=10)
    assert captured["wide_ids"] == [COMPANY_A]
    assert captured["selected"] == COMPANY_A
