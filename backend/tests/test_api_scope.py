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


def test_quality_query_uses_the_same_site_boundary(monkeypatch):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    main.quality_results(company_id=None, principal=principal(), limit=10)
    assert "s.id=ANY(CAST(:site_ids AS uuid[]))" in captured["sql"]
    assert captured["params"]["site_ids"] == [SITE_A]
    assert captured["params"]["wide_ids"] == []


def test_alerts_query_does_not_expose_company_wide_rows_to_site_user(monkeypatch):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    main.alerts(company_id=None, severity=None, status=None, principal=principal(), limit=10)
    assert "site_id=ANY(CAST(:site_ids AS uuid[]))" in captured["sql"]
    assert captured["params"]["site_ids"] == [SITE_A]
    assert captured["params"]["wide_ids"] == []
    assert "owner_role,due_at,action_status,acknowledged_by,resolution_note,closed_by,escalation_level,updated_at" in captured["sql"]


def test_company_wide_scope_does_not_include_sites_from_another_company(monkeypatch):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A, SITE_B],
        "company_wide_ids": [COMPANY_A],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    main.production_records(company_id=COMPANY_A, principal=principal(), limit=20)
    assert captured["params"]["wide_ids"] == [COMPANY_A]
    assert captured["params"]["selected"] == COMPANY_A
    assert "s.company_id=ANY(CAST(:wide_ids AS uuid[]))" in captured["sql"]


def test_site_user_cannot_read_company_level_shipments(monkeypatch):
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    with pytest.raises(HTTPException) as error:
        main.shipments(company_id=COMPANY_A, principal=principal(), limit=10)
    assert error.value.status_code == 403


@pytest.mark.parametrize("endpoint,permission,site_predicate", [
    (main.assets, "assets:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.asset_fmea, "assets:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.asset_reliability_analysis, "assets:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.asset_failures, "assets:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.energy_readings, "energy:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.maintenance_plans, "maintenance:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.work_orders, "maintenance:read", "s.id=ANY(CAST(:site_ids AS uuid[]))"),
    (main.workforce_summary, "people:read", "site_id=ANY(CAST(:site_ids AS uuid[]))"),
])
def test_site_scoped_collections_apply_site_filter(monkeypatch, endpoint, permission, site_predicate):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    endpoint(company_id=None, principal=principal(), limit=17)
    assert site_predicate in captured["sql"]
    assert captured["params"]["site_ids"] == [SITE_A]
    assert captured["params"]["wide_ids"] == []
    assert captured["params"]["limit"] == 17


def test_kpi_observations_limit_company_rows_to_company_wide_scope(monkeypatch):
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    main.kpi_observations(kpi_code="OEE", company_id=None, principal=principal(), limit=12)
    assert "site_id IS NULL AND company_id=ANY(CAST(:wide_ids AS uuid[]))" in captured["sql"]
    assert captured["params"]["site_ids"] == [SITE_A]
    assert captured["params"]["wide_ids"] == []
    assert captured["params"]["kpi_code"] == "OEE"



def test_kpi_observations_apply_time_window_filters(monkeypatch):
    from datetime import datetime, timezone
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = datetime(2026, 1, 31, tzinfo=timezone.utc)
    main.kpi_observations(
        kpi_code="production_daily", company_id=COMPANY_A,
        from_ts=start, to_ts=end, principal=principal(), limit=100,
    )
    assert captured["params"]["from_ts"] == start
    assert captured["params"]["to_ts"] == end
    assert "period_start >= CAST(:from_ts AS timestamptz)" in captured["sql"]
    assert "period_end <= CAST(:to_ts AS timestamptz)" in captured["sql"]


def test_kpi_observations_reject_reversed_time_window(monkeypatch):
    from datetime import datetime, timezone
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    start = datetime(2026, 2, 1, tzinfo=timezone.utc)
    end = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with pytest.raises(HTTPException) as error:
        main.kpi_observations(
            kpi_code="production_daily", company_id=COMPANY_A,
            from_ts=start, to_ts=end, principal=principal(), limit=100,
        )
    assert error.value.status_code == 400


@pytest.mark.parametrize("endpoint,permission,table_alias", [
    (main.production_records, "production:read", "pr"),
    (main.energy_readings, "energy:read", "er"),
])
def test_operational_series_apply_time_window_filters(monkeypatch, endpoint, permission, table_alias):
    from datetime import datetime, timezone
    captured = {}
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    monkeypatch.setattr(main, "_query", lambda sql, params: captured.update(sql=sql, params=params) or [])
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = datetime(2026, 1, 31, tzinfo=timezone.utc)
    endpoint(company_id=COMPANY_A, from_ts=start, to_ts=end, principal=principal(), limit=40)
    assert captured["params"]["from_ts"] == start
    assert captured["params"]["to_ts"] == end
    assert f"{table_alias}.period_start >= CAST(:from_ts AS timestamptz)" in captured["sql"]
    assert f"{table_alias}.period_end <= CAST(:to_ts AS timestamptz)" in captured["sql"]


@pytest.mark.parametrize("endpoint", [main.production_records, main.energy_readings])
def test_operational_series_reject_reversed_time_window(monkeypatch, endpoint):
    from datetime import datetime, timezone
    monkeypatch.setattr(main, "authorized_access", lambda *_: {
        "company_ids": [COMPANY_A], "site_ids": [SITE_A], "company_wide_ids": [],
    })
    with pytest.raises(HTTPException) as error:
        endpoint(
            company_id=COMPANY_A,
            from_ts=datetime(2026, 2, 1, tzinfo=timezone.utc),
            to_ts=datetime(2026, 1, 1, tzinfo=timezone.utc),
            principal=principal(), limit=40,
        )
    assert error.value.status_code == 400
