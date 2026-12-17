"""Real PostgreSQL row-isolation tests for every site-linked API domain.

Skipped locally unless DATABASE_URL is configured. CI provisions a disposable
PostgreSQL database and runs this test with synthetic records in two sites.
"""
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from app import main

pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL"),
    reason="DATABASE_URL is required for PostgreSQL integration tests",
)


def test_site_scoped_endpoints_never_return_another_sites_rows(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    company_id, site_a, site_b, unit_a, unit_b, product_id = [str(uuid4()) for _ in range(6)]
    production_a, production_b = str(uuid4()), str(uuid4())
    quality_a, quality_b = str(uuid4()), str(uuid4())
    asset_a, asset_b = str(uuid4()), str(uuid4())
    energy_a, energy_b = str(uuid4()), str(uuid4())
    work_a, work_b = str(uuid4()), str(uuid4())
    alert_a, alert_b = str(uuid4()), str(uuid4())
    kpi_a, kpi_b = str(uuid4()), str(uuid4())
    workforce_a, workforce_b = str(uuid4()), str(uuid4())
    failure_a, failure_b = str(uuid4()), str(uuid4())
    plan_a, plan_b = str(uuid4()), str(uuid4())
    fmea_a, fmea_b = str(uuid4()), str(uuid4())
    marker = "it-" + uuid4().hex[:12]
    principal = {"iss": "integration-test", "sub": "site-a"}
    try:
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO companies(id,code,name_fa,company_type)
                VALUES (:id,:code,'Integration test','operating')
            """), {"id": company_id, "code": marker})
            conn.execute(text("""
                INSERT INTO sites(id,company_id,code,name)
                VALUES (:a,:company,:ca,'Site A'),(:b,:company,:cb,'Site B')
            """), {"a": site_a, "b": site_b, "company": company_id,
                  "ca": marker + "-A", "cb": marker + "-B"})
            conn.execute(text("""
                INSERT INTO units(id,site_id,code,name)
                VALUES (:a,:sa,:ca,'Unit A'),(:b,:sb,:cb,'Unit B')
            """), {"a": unit_a, "b": unit_b, "sa": site_a, "sb": site_b,
                  "ca": marker + "-UA", "cb": marker + "-UB"})
            conn.execute(text("""
                INSERT INTO products(id,company_id,product_code,name,base_unit)
                VALUES (:id,:company,:code,'Test product','ton')
            """), {"id": product_id, "company": company_id, "code": marker})
            conn.execute(text("""
                INSERT INTO production_records
                  (id,unit_id,product_id,period_start,period_end,quantity,unit_code,
                   record_status,source_system,source_record_id)
                VALUES
                  (:a,:ua,:product,now()-interval '2 hours',now()-interval '1 hour',
                   10,'ton','validated','integration',:sa),
                  (:b,:ub,:product,now()-interval '2 hours',now()-interval '1 hour',
                   20,'ton','validated','integration',:sb)
            """), {"a": production_a, "b": production_b, "ua": unit_a, "ub": unit_b,
                  "product": product_id, "sa": marker + "-production-A",
                  "sb": marker + "-production-B"})
            conn.execute(text("""
                INSERT INTO quality_results
                  (id,production_record_id,parameter_code,parameter_name,numeric_value,
                   unit_code,result_status,sampled_at)
                VALUES
                  (:a,:pa,'purity','Purity',99.1,'%','pass',now()),
                  (:b,:pb,'purity','Purity',98.2,'%','pass',now())
            """), {"a": quality_a, "b": quality_b, "pa": production_a, "pb": production_b})
            conn.execute(text("""
                INSERT INTO assets(id,unit_id,asset_tag,name,criticality,status)
                VALUES (:a,:ua,:ta,'Asset A','high','running'),
                       (:b,:ub,:tb,'Asset B','high','running')
            """), {"a": asset_a, "b": asset_b, "ua": unit_a, "ub": unit_b,
                  "ta": marker + "-AS-A", "tb": marker + "-AS-B"})
            conn.execute(text("""
                INSERT INTO energy_readings
                  (id,unit_id,carrier_code,period_start,period_end,consumption,
                   unit_code,source_system,source_record_id)
                VALUES
                  (:a,:ua,'gas',now()-interval '2 hours',now()-interval '1 hour',
                   100,'m3','integration',:sa),
                  (:b,:ub,'gas',now()-interval '2 hours',now()-interval '1 hour',
                   200,'m3','integration',:sb)
            """), {"a": energy_a, "b": energy_b, "ua": unit_a, "ub": unit_b,
                  "sa": marker + "-energy-A", "sb": marker + "-energy-B"})
            conn.execute(text("""
                INSERT INTO work_orders(id,asset_id,work_order_code,work_type,source_system)
                VALUES (:a,:aa,:ca,'inspection','integration'),
                       (:b,:ab,:cb,'inspection','integration')
            """), {"a": work_a, "b": work_b, "aa": asset_a, "ab": asset_b,
                  "ca": marker + "-WO-A", "cb": marker + "-WO-B"})
            conn.execute(text("""
                INSERT INTO failure_events
                  (id,asset_id,failure_code,failure_mode,severity,failure_status,
                   detected_at,source_system,source_record_id)
                VALUES
                  (:a,:aa,:ca,'Seal leakage','high','open',now(),'integration',:sa),
                  (:b,:ab,:cb,'Bearing wear','medium','open',now(),'integration',:sb)
            """), {"a": failure_a, "b": failure_b, "aa": asset_a, "ab": asset_b,
                  "ca": marker + "-FE-A", "cb": marker + "-FE-B",
                  "sa": marker + "-failure-A", "sb": marker + "-failure-B"})
            conn.execute(text("""
                INSERT INTO maintenance_plans
                  (id,plan_code,asset_id,strategy,interval_days,next_due_at,priority,
                   task_description,owner_role,source_system,source_record_id)
                VALUES
                  (:a,:ca,:aa,'time_based',30,now()-interval '2 days','high',
                   'Inspect asset A','maintenance','integration',:sa),
                  (:b,:cb,:ab,'inspection',14,now()-interval '2 days','medium',
                   'Inspect asset B','maintenance','integration',:sb)
            """), {"a": plan_a, "b": plan_b, "aa": asset_a, "ab": asset_b,
                  "ca": marker + "-PM-A", "cb": marker + "-PM-B",
                  "sa": marker + "-plan-A", "sb": marker + "-plan-B"})
            conn.execute(text("""
                INSERT INTO asset_fmea
                  (id,asset_id,fmea_code,failure_mode,failure_effect,severity,occurrence,
                   detection,action_status,source_system,source_record_id)
                VALUES
                  (:a,:aa,:ca,'Seal failure','Leak and reduced availability',8,4,5,
                   'planned','integration',:sa),
                  (:b,:ab,:cb,'Bearing failure','Unexpected unit stoppage',7,3,4,
                   'planned','integration',:sb)
            """), {"a": fmea_a, "b": fmea_b, "aa": asset_a, "ab": asset_b,
                  "ca": marker + "-FMEA-A", "cb": marker + "-FMEA-B",
                  "sa": marker + "-fmea-A", "sb": marker + "-fmea-B"})
            conn.execute(text("""
                INSERT INTO alerts(id,company_id,site_id,unit_id,alert_code,severity,
                                    title,occurred_at,source_system)
                VALUES (:a,:company,:sa,:ua,:ca,'warning','Alert A',now(),'integration'),
                       (:b,:company,:sb,:ub,:cb,'warning','Alert B',now(),'integration')
            """), {"a": alert_a, "b": alert_b, "company": company_id,
                  "sa": site_a, "sb": site_b, "ua": unit_a, "ub": unit_b,
                  "ca": marker + "-AL-A", "cb": marker + "-AL-B"})
            conn.execute(text("""
                INSERT INTO kpi_observations
                  (id,company_id,site_id,unit_id,kpi_code,period_start,period_end,
                   actual_value,unit_code,calculation_version)
                VALUES
                  (:a,:company,:sa,:ua,'site_test',now()-interval '2 hours',
                   now()-interval '1 hour',10,'ton','it-v1'),
                  (:b,:company,:sb,:ub,'site_test',now()-interval '2 hours',
                   now()-interval '1 hour',20,'ton','it-v1')
            """), {"a": kpi_a, "b": kpi_b, "company": company_id,
                  "sa": site_a, "sb": site_b, "ua": unit_a, "ub": unit_b})
            conn.execute(text("""
                INSERT INTO workforce_observations
                  (id,company_id,site_id,period_start,period_end,function_code,
                   planned_headcount,present_headcount)
                VALUES
                  (:a,:company,:sa,now()-interval '2 hours',now()-interval '1 hour','ops',10,9),
                  (:b,:company,:sb,now()-interval '2 hours',now()-interval '1 hour','ops',20,18)
            """), {"a": workforce_a, "b": workforce_b, "company": company_id,
                  "sa": site_a, "sb": site_b})

        monkeypatch.setattr(main, "authorized_access", lambda *_: {
            "company_ids": [company_id], "site_ids": [site_a], "company_wide_ids": [],
        })

        checks = [
            (main.production_records(company_id=company_id, principal=principal, limit=100),
             {production_a}, "id"),
            (main.quality_results(company_id=company_id, principal=principal, limit=100),
             {quality_a}, "id"),
            (main.assets(company_id=company_id, principal=principal, limit=100),
             {asset_a}, "id"),
            (main.energy_readings(company_id=company_id, principal=principal, limit=100),
             {energy_a}, "id"),
            (main.work_orders(company_id=company_id, principal=principal, limit=100),
             {work_a}, "id"),
            (main.asset_failures(company_id=company_id, principal=principal, limit=100),
             {failure_a}, "id"),
            (main.maintenance_plans(company_id=company_id, principal=principal, limit=100),
             {plan_a}, "id"),
            (main.asset_fmea(company_id=company_id, principal=principal, limit=100),
             {fmea_a}, "id"),
            (main.alerts(company_id=company_id, principal=principal, limit=100),
             {alert_a}, "id"),
            (main.kpi_observations(kpi_code="site_test", company_id=company_id,
                                   principal=principal, limit=100),
             {kpi_a}, "id"),
            (main.workforce_summary(company_id=company_id, principal=principal, limit=100),
             {workforce_a}, "id"),
        ]
        for response, expected_ids, key in checks:
            actual_ids = {str(row[key]) for row in response["data"]}
            assert actual_ids == expected_ids
            assert {str(row["site_id"]) for row in response["data"]} == {site_a}
            assert response["meta"]["data_status"] == "simulated"
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM workforce_observations WHERE id IN (:a,:b)"),
                         {"a": workforce_a, "b": workforce_b})
            conn.execute(text("DELETE FROM asset_fmea WHERE id IN (:a,:b)"),
                         {"a": fmea_a, "b": fmea_b})
            conn.execute(text("DELETE FROM maintenance_plans WHERE id IN (:a,:b)"),
                         {"a": plan_a, "b": plan_b})
            conn.execute(text("DELETE FROM failure_events WHERE id IN (:a,:b)"),
                         {"a": failure_a, "b": failure_b})
            conn.execute(text("DELETE FROM kpi_observations WHERE id IN (:a,:b)"),
                         {"a": kpi_a, "b": kpi_b})
            conn.execute(text("DELETE FROM alerts WHERE id IN (:a,:b)"),
                         {"a": alert_a, "b": alert_b})
            conn.execute(text("DELETE FROM work_orders WHERE id IN (:a,:b)"),
                         {"a": work_a, "b": work_b})
            conn.execute(text("DELETE FROM energy_readings WHERE id IN (:a,:b)"),
                         {"a": energy_a, "b": energy_b})
            conn.execute(text("DELETE FROM assets WHERE id IN (:a,:b)"),
                         {"a": asset_a, "b": asset_b})
            conn.execute(text("DELETE FROM quality_results WHERE id IN (:a,:b)"),
                         {"a": quality_a, "b": quality_b})
            conn.execute(text("DELETE FROM production_records WHERE id IN (:a,:b)"),
                         {"a": production_a, "b": production_b})
            conn.execute(text("DELETE FROM products WHERE id=:id"), {"id": product_id})
            conn.execute(text("DELETE FROM units WHERE id IN (:a,:b)"),
                         {"a": unit_a, "b": unit_b})
            conn.execute(text("DELETE FROM sites WHERE id IN (:a,:b)"),
                         {"a": site_a, "b": site_b})
            conn.execute(text("DELETE FROM companies WHERE id=:id"), {"id": company_id})
        engine.dispose()
