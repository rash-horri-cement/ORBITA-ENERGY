# ORBITA ENERGY — Data Quality Controls

**Status:** Proposed ingestion and governance standard. Not implemented in a production pipeline.

## 1. Purpose and boundary

Define repeatable quality checks before industrial, laboratory, ERP, maintenance, logistics, or workforce data is accepted by the holding data platform. The current GitHub Pages demo remains simulated. No source-system connector or production ingestion service is deployed.

Quality validation is separate from authorization: a valid record can still be inaccessible to a user outside its company/site scope. Validation must never bypass the API's read-only boundary or create a route for sending commands to PLC/DCS systems.

## 2. Validation stages

1. **Transport and envelope:** authenticate the source integration, verify message size and schema version, record receipt time, and reject malformed envelopes.
2. **Identity and mapping:** resolve source system, company, site, unit, asset, product, and source-record identifiers against approved master data.
3. **Type and unit checks:** validate data types, required units, precision, enumerations, and allowed nullability. Never silently convert an unknown unit.
4. **Temporal checks:** require timezone-aware timestamps, normalize stored timestamps to UTC, validate period_start < period_end, and flag implausible future or stale readings.
5. **Domain checks:** apply field-specific ranges and cross-field consistency rules approved by the accountable process owner.
6. **Duplicate and ordering checks:** use source_system + source_record_id (and source version where available) as an idempotency key; detect duplicates, late arrivals, and out-of-order updates.
7. **Reconciliation:** compare aggregates with approved source totals and independent records where available.
8. **Publication:** publish only accepted records to curated datasets; retain rejected or quarantined records outside operational reporting until reviewed.

## 3. Common data contract

Every ingested observation should carry:
- stable record ID and schema version
- source system and source record ID
- company/site/unit identifiers where applicable
- event time and ingestion time, both timezone-aware
- value, canonical unit code, and quality status
- validation outcome and stable reason code
- lineage reference and transformation/calculation version

Recommended quality states: `accepted`, `accepted_with_warning`, `quarantined`, `rejected`, `superseded`. State transitions must be recorded; a rejected record must not silently become accepted.

## 4. Domain rule catalogue

| Domain | Example validation | Failure handling |
|---|---|---|
| Production | positive quantity where required; known product/unit; valid period; no duplicate source key | quarantine and reconcile against shift/production totals |
| Laboratory | known parameter and unit; sample timestamp; result within approved method limits | quarantine; quality owner review |
| Energy | known carrier and unit; non-negative consumption where domain requires; valid meter/period mapping | quarantine; meter and unit review |
| Assets | asset tag unique within agreed scope; valid unit/site relationship; approved status | reject invalid master-data references |
| Maintenance | work order references an existing asset; valid status transitions and timestamps | quarantine for CMMS reconciliation |
| Alerts | known severity/status; occurrence time; valid company/site relationship | reject malformed events; preserve source trace |
| KPI | registered KPI code, formula version, unit, period, and ownership; target/value consistency | do not publish until KPI owner approves |
| Workforce aggregate | approved aggregation level; no employee-level payload in aggregate endpoint; valid period | quarantine; privacy and HR owner review |
| Shipments | known product, destination, unit and status; planned/actual dates consistent | quarantine for commercial-document reconciliation |

Numeric thresholds are intentionally not hard-coded here. They must be approved per product, process, instrument, site, and measurement method; generic limits could hide real process exceptions.

## 5. Quality dimensions and service indicators

Track at least:
- **Completeness:** required fields populated / required fields expected.
- **Validity:** records passing schema and domain rules / records evaluated.
- **Uniqueness:** non-duplicate records / records received.
- **Timeliness:** records arriving within the agreed latency window.
- **Consistency:** records agreeing across related systems and master data.
- **Accuracy/reconciliation:** difference from an authoritative source or approved control total.

Every metric must state its numerator, denominator, observation window, owner, and exclusion rules. Do not combine different domains into one score without showing the underlying dimensions.

## 6. Quarantine and exception workflow

- Preserve the original source payload in a restricted landing area with encryption and access logging.
- Store only the minimum data needed for diagnosis; avoid employee personal data and credentials.
- Assign a stable reason code, source reference, received timestamp, and responsible data owner.
- Provide a controlled review workflow with approve, correct-at-source, replay, or reject outcomes.
- Corrections must retain lineage to the original record; never overwrite source history without trace.
- Reprocessing must be idempotent and must not duplicate downstream observations.
- Escalate repeated failures, stale feeds, and reconciliation drift to the relevant system/data owner.

## 7. Operational controls

- Separate source credentials, ingestion identity, read API identity, and audit collector identity.
- The dashboard/API database account remains SELECT-only.
- Ingestion writes only through a separately governed service and narrowly scoped database permissions.
- Use TLS, secret management, network allowlists, bounded queues, retry limits, dead-letter handling, and monitored clock synchronization.
- Keep OT acquisition on an approved read-only historian/gateway path across an OT/IT DMZ; no inbound control path to PLC/DCS.
- Version schemas and transformations; test backward compatibility before rollout.

## 8. Acceptance tests before production

1. Missing required field is quarantined with a stable reason code.
2. Unknown unit is not silently converted.
3. Duplicate source key is idempotent.
4. Late and out-of-order events are traceable.
5. Invalid company/site/unit relationship is rejected.
6. Site-scoped data remains isolated after ingestion and at every API endpoint.
7. Quarantined records are absent from curated KPIs and executive reports.
8. Reconciliation differences create an owned exception.
9. Reprocessing does not create duplicates.
10. No ingestion or quality workflow can issue PLC/DCS commands.

## 9. Ownership and approval

Each domain requires a named business data owner, technical source owner, quality-rule approver, and escalation route. Production thresholds, retention periods, and service-level objectives remain pending formal approval by the holding and relevant operating companies.

## 10. Current limitations

This document is a proposed standard only. The repository currently contains a static simulated dashboard, a proposed PostgreSQL schema, and a read-only backend scaffold. No production ingestion pipeline, quarantine service, source connector, live quality monitor, or real industrial integration is deployed.
