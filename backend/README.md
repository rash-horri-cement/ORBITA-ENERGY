# ORBITA ENERGY API — starter

This is a secured-read-only API starter, not a production deployment. GitHub Pages remains a static demo until an API host, identity provider and approved data pipeline are provisioned.

## Local setup
1. Install Docker Engine and Docker Compose.
2. Copy `.env.example` to `.env`; configure the real OIDC issuer, audience and JWKS URL.
3. Set strong local-only values for `POSTGRES_PASSWORD` and `API_DB_PASSWORD`.
4. Run `docker compose up --build` from this directory.
5. The schema is initialized automatically only when PostgreSQL starts with an empty data volume. Existing volumes require a reviewed migration; changing `database/schema.sql` does not update an existing database. Migration 002 is at `database/migrations/002_rbac.sql`; take a backup and obtain change approval before applying it to an existing database.
6. Open `http://127.0.0.1:8000/docs` locally. The API port is bound to loopback only.

## Read-only API
- Health: `/health/live`, `/health/ready`
- Organization: `GET /api/v1/companies`, `GET /api/v1/sites`
- Operations: `GET /api/v1/production/records`, `GET /api/v1/quality/results`
- Assets and maintenance: `GET /api/v1/assets`, `GET /api/v1/maintenance/work-orders`
- Energy: `GET /api/v1/energy/readings`
- Projects and commerce: `GET /api/v1/projects`, `GET /api/v1/shipments`
- Alerts and KPIs: `GET /api/v1/alerts`, `GET /api/v1/kpis/observations`
- Workforce: `GET /api/v1/workforce/summary` (aggregate counts only)

All collection endpoints enforce both the OIDC token scope and database-backed role permission. The API resolves the caller by the exact `iss` + `sub` identity pair and checks that the account is active. Site-level assignments are now enforced in site-linked endpoints: sites, production, quality, assets, energy, work orders, alerts, KPIs and aggregate workforce. Every such query filters by the exact authorized `site_id` values or by explicitly company-wide assignments. Company-level entities without a site key (projects and shipments) require company-wide scope. A token-supplied `company_ids` claim is never treated as an authorization source.

## Role catalog
- `holding_admin`: holding-wide read access when explicitly assigned a global scope.
- `company_manager`: all read domains within assigned company.
- `operations`: production, quality, energy, alerts and assets.
- `maintenance`: assets, work orders and alerts.
- `commerce`: shipments and commercial KPIs.
- `people_analyst`: aggregate workforce data only.
- `auditor`: organization, KPI and alert read access.

The SQL schema seeds role definitions and permission mappings. The role/access guide is in `docs/ROLE-ACCESS-MATRIX.md`. It does not create users or assign roles automatically. An authorized database administrator must provision the user's OIDC issuer and subject in `app_users`, then assign the least-privilege role and company/site scope in `user_role_scopes`. Never grant global scope by default. Review assignments with the organization's security owner before enabling accounts.

Example provisioning pattern (replace placeholders with verified values; execute only through an approved DBA process):
```sql
INSERT INTO app_users(identity_provider, subject_id, display_name)
VALUES ('https://YOUR-APPROVED-ISSUER/', 'VERIFIED-OIDC-SUBJECT', 'Display name')
ON CONFLICT(identity_provider, subject_id) DO NOTHING;

-- Then assign the approved role to the verified user and company/site.
-- Use company_id for company scope; set both company_id and site_id for site scope.
-- Leave both NULL only for an explicitly approved holding-wide assignment.
```

## Database and security
- API uses a dedicated PostgreSQL login with SELECT-only grants.
- JWT signature, issuer, audience and required time/identity claims are validated using the configured OIDC JWKS.
- API exposes GET only and contains no PLC/DCS command route.
- Workforce endpoint returns aggregate data only.
- All API response metadata remains `simulated` until a reviewed live ingestion pipeline is enabled.
- Company and site scope are checked server-side on every business endpoint. Site-only users cannot read company-level project or shipment records; mixed company/site records are filtered by exact site IDs.

## Tests and CI
Run from this directory:
```bash
pip install -r requirements.txt
python -m compileall -q app tests
pytest -q
```
GitHub Actions compiles the backend, validates the OpenAPI YAML, initializes PostgreSQL 16, reapplies the RBAC migration twice, verifies the API database role cannot write, and runs the authorization/API test suite. HTTP-level tests exercise scoped endpoints and denial cases; a real PostgreSQL integration test verifies that a site-scoped user cannot see another site's production, quality, asset, energy, maintenance, alert, KPI or aggregate workforce records. The latest verified CI run completed with 37 tests passing. These automated checks do not replace a broader production-like integration suite or independent security review.

## Before production
Configure real OIDC, secret management, TLS, rate limiting, structured audit logging, backup/restore, database migrations, monitoring, integration tests and an independent security review. Confirm the legal company/site hierarchy and role matrix with the holding. Connect OT data only through approved read-only historian/gateway infrastructure in a segmented OT/DMZ design. No production data or credentials belong in this repository.
