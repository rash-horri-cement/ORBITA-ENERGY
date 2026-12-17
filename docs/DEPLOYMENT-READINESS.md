# ORBITA ENERGY — Deployment Readiness

**Current status: NOT READY FOR PRODUCTION.** This checklist separates repository work from infrastructure and governance tasks requiring holding approval.

## Verified in repository CI

- [x] PostgreSQL schema initializes in CI.
- [x] RBAC migration can be applied twice in CI.
- [x] OIDC JWT validation uses configured issuer, audience and JWKS.
- [x] API routes are GET-only; no PLC/DCS command endpoint exists.
- [x] Company and site scopes are enforced in the read API.
- [x] HTTP-level authorization tests run through FastAPI TestClient.
- [x] PostgreSQL integration test verifies site isolation across production, quality, assets, energy, work orders, alerts, KPI observations and aggregate workforce (37 tests passed in CI run 50062212096).
- [x] CI checks that the API database role has SELECT but not INSERT/UPDATE/DELETE on operational tables.
- [x] OpenAPI YAML is parsed during CI.

## Required before any production deployment

### Governance
- [ ] Holding approves the legal company/site hierarchy and data owners.
- [ ] Security owner approves role matrix, global-scope assignments and access review cadence.
- [ ] Data owners approve KPI definitions, units, targets, quality rules and reporting periods.
- [ ] Privacy/legal owners approve workforce aggregation, audit fields, IP handling and retention.

### Infrastructure
- [ ] Production host and region are approved.
- [ ] TLS termination, DNS, firewall and inbound allow-list are configured.
- [ ] Secrets are stored in a secret manager; no production secrets or environment files are committed to source control.
- [ ] PostgreSQL backups, encryption, restore drills, retention and recovery objectives are approved.
- [ ] Monitoring, alerting, log collection, patching and incident response are assigned.
- [ ] Rate limiting and API gateway protections are enabled.

### Identity and authorization
- [ ] Production OIDC issuer, audience and JWKS endpoint are supplied by the approved identity team.
- [ ] Token lifetime, key rotation, revocation and clock synchronization are verified.
- [ ] Real users are provisioned with least-privilege roles through an approved DBA workflow.
- [ ] Independent penetration test and authorization review pass.
- [ ] Site-scope and company-scope regression tests pass against production-like data.

### Audit and operations
- [ ] Independent append-only audit collector and storage are provisioned.
- [ ] Audit service identity has INSERT-only access; API runtime identity remains SELECT-only.
- [ ] Audit delivery, outage, retry, duplicate and tamper-evidence tests pass.
- [ ] Runbooks exist for restore, credential rotation, access revocation and incident handling.

### OT / industrial integration
- [ ] OT owner approves the data-source inventory and network zoning.
- [ ] Data passes through an approved historian or read-only gateway and OT/DMZ boundary.
- [ ] No inbound path from the dashboard/API to PLC/DCS control networks is permitted.
- [ ] Data quality, timestamps, units, lineage and stale-data alarms are validated.
- [ ] A staged pilot is signed off by plant operations and cybersecurity.

## Current limitations

- GitHub Pages is a static demonstration; dashboard values are simulated.
- The backend is a starter service and has not been deployed to a production host.
- No production OIDC tenant, production database, secrets, TLS domain or OT gateway has been supplied.
- The audit event table exists in the schema, but a separate append-only audit collector is not yet deployed.
- Passing CI is evidence of automated checks, not a production security certification.

## Release gate

Do not enable live operational data or invite production users until every applicable checkbox has an accountable owner, evidence and formal approval. A successful CI run alone is not release approval.
