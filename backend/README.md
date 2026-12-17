# ORBITA ENERGY API — starter

This is a starter implementation, not a production deployment. The GitHub Pages dashboard remains a static demo until a separately secured API host is provisioned.

## Local setup
1. Install Docker Engine and Docker Compose.
2. Copy `.env.example` to `.env`; configure a real OIDC issuer, audience and JWKS URL from the chosen identity provider.
3. Set `POSTGRES_PASSWORD` in the shell to a strong local-only value.
4. Run from this directory: `docker compose up --build`.
5. Apply the schema automatically on the first empty database volume. Existing volumes are not reinitialized.
6. Open `http://127.0.0.1:8000/docs` only on the local machine.
7. The API connects as `orbita_api`, a dedicated PostgreSQL role granted SELECT only. The database owner credentials are used only by the database container during first-time initialization.

## Implemented starter routes
- `/health/live`, `/health/ready`
- `GET /api/v1/companies` — `org:read`
- `GET /api/v1/sites` — `org:read`, company scope required
- `GET /api/v1/production/records` — `production:read`, company scope required
- `GET /api/v1/alerts` — `alerts:read`, company scope required

Tokens must be signed with RS256 and contain standard OIDC claims. Company-limited tokens may include a `company_ids` claim containing authorized company UUIDs. The identity provider must issue the required scopes. Scope claims are normalized defensively; malformed claims grant no permissions. Company UUID claims are validated before database access.

## Tests and continuous integration
Run locally from this directory:
```bash
pip install -r requirements.txt
python -m compileall -q app tests
pytest -q
```
GitHub Actions runs compilation and unit tests on backend changes. Tests currently cover scope parsing, invalid or missing company scopes, UUID normalization, and simulated-data metadata. These tests do not replace integration tests against PostgreSQL or a security review.

## Before any shared or production deployment
- Replace the placeholder identity-provider values; never disable JWT validation.
- Add database-backed user/role assignments, company/site authorization, migrations, secret management, TLS termination, rate limiting, structured audit logging and backup/restore drills.
- Review all SQL and authorization rules with the data owner and security team.
- Keep the API on its dedicated SELECT-only database role. Do not expose database ports publicly.
- Connect OT data only through an approved read-only historian/gateway in a segmented OT/DMZ design. No PLC/DCS command route is included.
- Do not use real operational data until company/site scopes, retention, data classification and access approvals are signed off.

All API collection responses are marked `simulated` while the starter has no approved live ingestion pipeline. No credentials or real company data belong in this repository.
