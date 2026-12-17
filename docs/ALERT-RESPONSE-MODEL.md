# ORBITA ENERGY — Alert Response and Escalation Model

**Status:** Proposed operating model. The static dashboard contains illustrative alerts; production workflow and write actions are not deployed.

## Purpose

Turn an alarm into a managed, accountable action without allowing the dashboard to control industrial equipment. This model covers detection, triage, ownership, acknowledgement, investigation, resolution, closure, and escalation.

## Severity and response expectations

| Severity | Meaning | Required handling |
|---|---|---|
| Critical | Immediate threat to people, environment, asset integrity, or major business continuity | Notify the designated on-call authority immediately; follow the site's approved emergency procedure |
| Major | Material production, quality, reliability, delivery, or compliance impact | Assign an accountable role and escalate if acknowledgement or action is overdue |
| Warning | Deviation requiring investigation or corrective action | Assign an owner and due date based on the approved site SLA |
| Info | Operational information without an immediate action requirement | Record and review in routine reporting |

No universal response-minute targets are hard-coded. Each operating company must approve response and escalation SLAs based on its hazard studies, operating procedures, staffing, and regulatory duties.

## Lifecycle

1. **Detected:** source event is received with source ID, timestamp, company/site, domain, and severity.
2. **Validated:** schema, timestamp, source identity, and scope are checked; invalid events are quarantined.
3. **Triaged:** duplicate/correlated events are grouped; severity and business impact are confirmed by an authorized role.
4. **Assigned:** an accountable role is assigned with a due time and escalation policy.
5. **Acknowledged:** the responsible role confirms receipt; acknowledgement identity and time are retained.
6. **In progress / blocked:** investigation and corrective work are tracked. A blocked item requires a reason and revised plan.
7. **Resolved:** evidence and a resolution note are recorded. Resolution does not automatically mean the source alarm has cleared.
8. **Closed:** an authorized reviewer verifies closure criteria and records who closed it.
9. **Reopened:** if the condition recurs or evidence is insufficient, the alert returns to an active state with full history retained.

## Required record fields

- alert ID, source system and source event ID
- company/site/unit/asset scope where applicable
- domain, severity, title, occurrence and receipt timestamps
- owner role, action status, due time, escalation level
- acknowledgement identity/time
- resolution evidence/note and closure identity/time
- request/correlation ID and immutable change history

The additive database migration `003_alert_lifecycle.sql` introduces lifecycle metadata and indexes. It does not create an alert mutation API. All operational updates must be performed through a separately authorized workflow service with audited state transitions.

## Escalation logic

Escalation is evaluated against approved company/site SLA rules:
- no owner before assignment deadline → notify domain coordinator
- no acknowledgement by SLA → notify on-call supervisor
- due time exceeded → escalate to department manager and mark overdue
- repeated recurrence or cross-domain impact → notify site/holding duty manager
- critical events → follow approved emergency notification process immediately

The platform is not an emergency alarm annunciator and must not replace certified safety systems, operator procedures, or emergency communications.

## Role separation

- **Source/integration service:** submits validated events; cannot assign or close them.
- **Domain coordinator:** triages and assigns within approved scope.
- **Action owner:** acknowledges and records progress/evidence.
- **Supervisor:** verifies resolution and closes within scope.
- **Auditor:** read-only access to lifecycle and history.
- **Holding administrator:** manages role/scope assignments; cannot bypass company/site authorization.

## Dashboard behavior

The operational view should support filters for company, site, domain, severity, action status, owner, overdue state, and date range. Each row should display age, due time, owner, last update, and escalation level. Detail view should show the complete event/action timeline and source lineage.

## Security and audit

- Enforce company/site scope on every read and write.
- Require explicit permissions for triage, assignment, acknowledgement, resolution, and closure.
- Record before/after state, actor, timestamp, reason, request ID, and approval reference.
- Keep the operational read API account SELECT-only.
- Do not expose a path from alert handling to PLC/DCS commands.
- Store only necessary personal identifiers; define retention and access policy before production.

## Acceptance tests

1. A site-scoped user sees only alerts from assigned sites.
2. A site-scoped user cannot assign or close alerts outside their scope.
3. A resolved/closed alert requires a resolution note.
4. Escalation level remains within the approved range.
5. Duplicate source events do not create duplicate active alerts.
6. Every lifecycle transition has an actor and timestamp in audit history.
7. A failed notification is visible and retried/escalated; it is not silently discarded.
8. Critical events are never represented as a substitute for certified safety alarms.

## Current limitations

The current web dashboard is a simulated static demo. The API is read-only. This document and migration define a future governed workflow; they do not activate production notifications, SLA timers, alert updates, or industrial alarm connections.
