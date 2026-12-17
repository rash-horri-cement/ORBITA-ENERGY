# ORBITA ENERGY — KPI and Data Governance Catalogue

**Status:** Proposed governance baseline. Definitions, targets and ownership require approval by each company data owner before operational use.

## 1. Governance principles

1. Every KPI has one accountable business owner and one technical steward.
2. Definitions, numerator, denominator, unit, calendar, exclusions and revision history are version-controlled.
3. No target, alarm threshold or benchmark is invented by the dashboard team.
4. Every observation carries its source, event time, ingestion time, quality state and calculation version.
5. Missing, stale, estimated and rejected data must remain distinguishable; never silently convert missing values to zero.
6. Cross-company comparisons require harmonized product, unit, operating-calendar and boundary definitions.
7. Workforce reporting remains aggregate; employee-level personal data is outside this dashboard's scope.

## 2. Candidate KPI dictionary

| Domain | KPI | Candidate definition | Unit / interpretation | Required owner approval |
|---|---|---|---|---|
| Production | Actual production | Sum of validated production quantities in the reporting window | Product base unit | Production |
| Production | Plan attainment | Actual production divided by approved production plan, multiplied by 100 | %; plan version and period must match | Planning + Production |
| Operations | Availability | Operating time divided by planned production time, multiplied by 100 | %; approved downtime classification required | Operations |
| Operations | Performance | Actual operating rate divided by approved ideal rate for the same product and window | %; ideal-rate source and product grade required | Process engineering |
| Operations | Quality rate | Good output divided by total output, multiplied by 100 | %; quality disposition and rework rules required | Quality |
| Operations | OEE | Availability × Performance × Quality rate | %; calculate only when all three components share boundaries and period | Operations + Quality |
| Reliability | MTBF | Operating time divided by count of qualifying functional failures | Hours; failure taxonomy and asset boundary required | Reliability |
| Reliability | MTTR | Corrective repair duration divided by qualifying repair events | Hours; repair start/end rules required | Maintenance |
| Energy | Specific energy consumption | Approved energy consumption divided by corresponding production output | Energy unit per product base unit; carrier conversion rules required | Energy + Production |
| Process | Yield | Approved saleable output divided by defined feed/input quantity | % or mass ratio; process boundary and inventory changes required | Process engineering |
| Projects | Progress variance | Actual progress minus approved planned progress at the same status date | Percentage points | Project controls |
| Commerce | On-time dispatch | Shipments dispatched on or before approved committed date divided by eligible shipments | %; partial shipments and date changes require rules | Commerce |
| Workforce | Shift coverage | Present qualified headcount divided by planned qualified headcount | %; aggregate only and role qualification rules required | HR + Operations |

These are candidate definitions, not approved holding-wide standards. Each company may require product- or process-specific variants.

## 3. Observation contract

Every KPI or operational observation should include:
- Stable company, site, unit and asset identifiers where applicable.
- KPI or measurement code and human-readable definition version.
- Period start and end in UTC, plus the originating site's timezone where needed.
- Numeric value and explicit unit code.
- Source system and source record identifier.
- Ingestion timestamp, source event timestamp and data freshness state.
- Quality status such as good, estimated, stale, rejected or missing.
- Calculation version and lineage to source observations.
- Approved target reference and target version, when one exists.

## 4. Time and aggregation rules

- Store timestamps as timezone-aware values; normalize event instants to UTC.
- Retain site timezone for shift, day and month boundaries.
- Define whether periods are calendar-based, shift-based or rolling.
- Do not aggregate incompatible units without an approved conversion.
- Do not average ratios blindly: aggregate numerator and denominator first, then calculate the ratio.
- Preserve source precision; apply display rounding only at the presentation layer.
- Record late-arriving corrections and recompute affected periods using a traceable version.

## 5. Data quality controls

| Check | Expected behavior |
|---|---|
| Completeness | Required source fields and expected reporting intervals are present |
| Validity | Values satisfy schema, type, range and unit constraints |
| Consistency | Related totals, product identifiers and period boundaries reconcile |
| Timeliness | Data age is compared with an owner-approved freshness SLA |
| Uniqueness | Source system + source record identifier prevents duplicate ingestion |
| Referential integrity | Company/site/unit/asset relationships resolve to active master data |
| Plausibility | Domain rules flag suspicious values for review; they do not silently rewrite them |

A quality failure should create a traceable issue or alert, not an unreviewed correction.

## 6. Ownership and approval

- Holding data governance: common definitions, master identifiers and cross-company comparability.
- Company production owner: production plan, output boundaries and production calendar.
- Quality owner: release status, good output, rework and quality rate.
- Maintenance/reliability owner: asset criticality, failure coding, repair clocks and work-order status.
- Energy owner: meter hierarchy, carrier conversion, allocation and energy boundaries.
- Project controls: baseline approval, progress measurement and status date.
- Commerce: committed dates, shipment eligibility and dispatch event.
- HR: aggregate workforce measures and privacy/retention approval.
- IT/data platform: ingestion, lineage, access controls, monitoring and calculation versioning.

## 7. Release gate

Before a KPI appears as an authoritative operational measure, its owner must approve:
1. Definition and formula.
2. Source systems and data lineage.
3. Unit and conversion rules.
4. Reporting calendar and aggregation method.
5. Target and alarm thresholds, if applicable.
6. Quality checks, freshness SLA and exception handling.
7. Version and effective date.

Until approved, values must remain labelled as simulated, illustrative or provisional. The current GitHub Pages dashboard is a simulated demonstration and is not connected to production systems.
