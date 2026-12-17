# ORBITA ENERGY — Controlled Deployment Runbook

**Status:** Preparation guide only. No production environment is currently deployed.

## 1. Release gate

Do not deploy or connect live plant data until the holding's accountable owners approve:
- Legal company, site and unit hierarchy.
- Data owners, KPI definitions, units, targets and data-quality rules.
- OIDC issuer, audience, JWKS endpoint, token policy and user-provisioning process.
- Role/access matrix, global-scope exceptions and periodic access reviews.
- Hosting region, network zoning, TLS, firewall rules and API gateway policy.
- Privacy basis, workforce aggregation, audit fields and retention periods.
- OT source inventory and read-only historian/gateway design.

A green CI run is necessary but is not production approval.

## 2. Environment separation

Maintain separate development, staging and production environments:
- Separate PostgreSQL instances, OIDC applications, secrets and API origins.
- Never copy production credentials or personal data into development.
- Use synthetic data for automated tests and demonstrations.
- Restrict production administration to named, approved operators.
- Keep the GitHub Pages demonstration explicitly labelled as simulated.

## 3. Infrastructure preflight

Before staging:
1. Provision an approved Linux host or managed container platform in the approved region.
2. Configure DNS and TLS with automated certificate renewal.
3. Restrict inbound traffic to the approved API gateway or allow-list.
4. Place PostgreSQL on a private network; do not expose its port publicly.
5. Store secrets in a managed secret store and rotate them through an approved process.
6. Enable encrypted backups and perform a restore drill.
7. Configure centralized monitoring, alerting, time synchronization and incident ownership.
8. Apply rate limits, request-size limits and operational health checks.

## 4. Identity and database setup

- Obtain issuer, audience and JWKS values directly from the approved identity team.
- Verify key rotation, token expiry, clock synchronization and revocation behavior.
- Provision each user using the exact OIDC `iss` + `sub` pair.
- Assign only the minimum role and company/site scope approved by the data owner.
- Never infer authorization from user-supplied token claims such as `company_ids`.
- Keep `orbita_api` SELECT-only. Do not reuse it for migrations, provisioning or audit writes.
- Run schema changes using a separate migration identity and reviewed change process.

## 5. Staging acceptance

Before any production pilot:
- Run the full CI workflow and retain its run URL and commit SHA.
- Test company-wide and site-only users against at least two separate sites.
- Verify unauthorized company/site requests return 403 and malformed identity tokens return 401.
- Verify operational API credentials cannot INSERT, UPDATE, DELETE or perform DDL.
- Test backup restoration, secret rotation, user deactivation and access revocation.
- Complete an independent security and privacy review.
- Record approval from plant operations, IT security and data owners.

## 6. OT / industrial data boundary

- Read data only from an approved historian or read-only gateway.
- Keep OT, DMZ and IT zones segmented under the plant's approved network design.
- Permit only the minimum outbound data flow from the approved gateway toward the integration layer.
- Do not create PLC/DCS command, write, setpoint or control endpoints.
- Validate timestamps, time zones, engineering units, quality flags, source lineage and stale-data alarms.
- Start with a monitored, non-critical pilot; obtain written plant sign-off before expanding.

## 7. Rollback and incident response

- Keep the previous application image and database backup identifiable by release.
- Roll back application releases independently from database migrations where possible.
- Treat destructive or irreversible migrations as separate approved change events.
- On suspected credential compromise, revoke the identity/session, rotate affected secrets and preserve audit evidence.
- On data-quality or scope leakage incidents, disable the affected endpoint or integration, preserve logs and notify the assigned incident owner.
- Document recovery time and recovery point objectives before launch.

## 8. Go-live evidence

The release record must include:
- Commit SHA and successful CI run.
- Approved architecture, network and data-flow diagrams.
- OIDC and RBAC approval references.
- Database backup/restore evidence.
- Security, privacy and OT approvals.
- Named service owners, on-call contacts and incident runbooks.

## Current limitations

This repository contains a static simulated dashboard and a backend starter. No production host, OIDC tenant, production database, secrets manager, TLS domain, audit collector or OT gateway has been configured. This runbook does not authorize deployment or live-data connection.
