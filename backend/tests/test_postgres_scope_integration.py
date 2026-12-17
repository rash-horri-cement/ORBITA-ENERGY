"""Real PostgreSQL query tests. Skipped locally unless DATABASE_URL is configured."""
import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from app import main

pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL"),
    reason="DATABASE_URL is required for PostgreSQL integration tests",
)


def test_production_query_returns_only_the_authorized_site(monkeypatch):
    engine = create_engine(os.environ["DATABASE_URL"])
    company_id, site_a, site_b, unit_a, unit_b, product_id = [str(uuid4()) for _ in range(6)]
    record_a, record_b = str(uuid4()), str(uuid4())
    marker = "it-" + uuid4().hex[:12]
    try:
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO companies(id,code,name_fa,company_type)
                VALUES (:id,:code,:name,'operating')
            """), {"id": company_id, "code": marker, "name": "Integration test"})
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
                  (:ra,:ua,:product,now()-interval '2 hours',now()-interval '1 hour',
                   10,'ton','validated','integration',:sourcea),
                  (:rb,:ub,:product,now()-interval '2 hours',now()-interval '1 hour',
                   20,'ton','validated','integration',:sourceb)
            """), {"ra": record_a, "rb": record_b, "ua": unit_a, "ub": unit_b,
                  "product": product_id, "sourcea": marker + "-A", "sourceb": marker + "-B"})

        monkeypatch.setattr(main, "authorized_access", lambda *_: {
            "company_ids": [company_id], "site_ids": [site_a], "company_wide_ids": [],
        })
        result = main.production_records(company_id=company_id, principal={"iss": "test", "sub": "site-a"}, limit=100)
        returned_ids = {str(row["id"]) for row in result["data"]}
        assert record_a in returned_ids
        assert record_b not in returned_ids
        assert {str(row["site_id"]) for row in result["data"]} == {site_a}
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM production_records WHERE id IN (:a,:b)"),
                         {"a": record_a, "b": record_b})
            conn.execute(text("DELETE FROM products WHERE id=:id"), {"id": product_id})
            conn.execute(text("DELETE FROM units WHERE id IN (:a,:b)"), {"a": unit_a, "b": unit_b})
            conn.execute(text("DELETE FROM sites WHERE id IN (:a,:b)"), {"a": site_a, "b": site_b})
            conn.execute(text("DELETE FROM companies WHERE id=:id"), {"id": company_id})
        engine.dispose()
