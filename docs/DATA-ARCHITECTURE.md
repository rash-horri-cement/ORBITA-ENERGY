# ORBITA ENERGY — Central Data Architecture

> Status: proposed reference architecture for planning only. The current GitHub Pages application is a static demonstration. It has no production database, authentication service, API, ERP/SCADA connection, or live industrial telemetry.

## 1. Design goals

- Give the holding a consistent, consolidated view while preserving each company's ownership of its source records.
- Separate operational technology (OT) from enterprise IT.
- Permit telemetry ingestion only through approved, monitored, read-only paths.
- Standardize company, site, unit, equipment, product, time, unit-of-measure, and KPI definitions.
- Preserve source lineage, data quality, and audit history.
- Keep company-level access isolated by role and organizational scope.

## 2. Logical architecture

1. **Source systems at each company**
   - OT: SCADA/DCS/PLC historians and approved gateways.
   - Production: MES and production planning.
   - Quality: LIMS/QMS.
   - Assets: CMMS/EAM.
   - Enterprise: ERP, procurement, finance, sales.
   - Trade/logistics: contract, shipment, TMS and document systems.
   - People: HRIS and time/attendance.
   - Energy: meters and energy management systems.

2. **Site integration and OT/IT boundary**
   - Use a reviewed industrial DMZ and an approved read-only data gateway for OT data.
   - Do not expose PLC/DCS networks to the public internet or to the holding dashboard.
   - No write path, control command, setpoint change, or remote actuation is part of this design.
   - Apply allowlists, certificates, network segmentation, monitoring, buffering and time synchronization.

3. **Holding integration layer**
   - API gateway for enterprise applications.
   - Batch ETL/ELT and message ingestion where appropriate.
   - Schema validation, deduplication, unit conversion, timestamp normalization and quarantine of invalid records.

4. **Central data platform**
   - Raw/landing zone preserving source payloads.
   - Curated zone with validated, standardized records.
   - Warehouse/marts for approved holding and company KPIs.
   - Metadata catalog, lineage, retention rules and audit logs.

5. **Serving and applications**
   - KPI calculation service, alert rules, report generation and dashboard APIs.
   - Role- and company-scoped access.
   - The static demo must never be treated as an authoritative operational system.

## 3. Core logical entities

| Entity | Purpose | Key fields (illustrative) |
|---|---|---|
| Company | Legal/operational company | company_id, legal_name, status |
| Site | Physical facility | site_id, company_id, timezone |
| Unit | Plant or operating unit | unit_id, site_id, unit_code |
| Asset | Equipment register | asset_id, unit_id, tag, criticality |
| Product | Product and grade master | product_id, grade, base_uom |
| ProductionRecord | Period production result | record_id, unit_id, product_id, period_start, quantity, uom |
| QualityResult | Laboratory/quality result | result_id, product_id, batch_id, parameter, value, uom, status |
| WorkOrder | Maintenance work | work_order_id, asset_id, priority, status, dates |
| EnergyReading | Metered energy | meter_id, timestamp, carrier, value, uom |
| Project | Capital/project portfolio | project_id, company_id, baseline dates, status |
| Shipment | Export/domestic shipment | shipment_id, contract_id, product_id, quantity, destination, status |
| EmployeeAggregate | Aggregated workforce metrics | company_id, period, headcount, shift_coverage |
| Alert | Exception requiring action | alert_id, scope, severity, owner, due_at, status |
| KPIObservation | Calculated KPI result | kpi_id, scope, period, value, uom, quality_flag |

Personal employee records and other sensitive data should remain in their authorized source systems where possible; the holding layer should prefer minimum necessary aggregates.

## 4. Data contract for every observation

Every ingested observation should carry, where applicable:

- source_system and source_record_id
- company_id, site_id, unit_id, and asset_id/product_id
- event_time, received_time, and timezone
- metric_code, value, and unit_of_measure
- quality_status and validation_reason
- ingestion_batch_id and schema_version
- data_owner and classification

Do not silently replace missing, stale, estimated, or invalid values with zero. Preserve quality flags and display freshness in the user interface.

## 5. KPI governance

Before a KPI is used for cross-company comparison, approve:
- business definition and formula;
- numerator, denominator and inclusion/exclusion rules;
- unit and conversion basis;
- reporting period and timezone;
- source system and accountable data owner;
- target, tolerance, and treatment of missing data;
- version and effective date of the definition.

Initial KPI candidates: production actual, plan attainment, availability, OEE, yield, MTBF, MTTR, specific energy consumption, weighted project progress, on-time shipment, and maintenance backlog. Formula details must be validated with each company's process and reporting owners before production use.

## 6. Security and governance baseline

- OT/IT segmentation and industrial DMZ reviewed by qualified OT cybersecurity personnel.
- Strictly read-only OT data extraction; no PLC/DCS write capability.
- MFA, least privilege, role-based and company-scoped authorization.
- Encryption in transit and at rest; managed secrets and certificate rotation.
- Centralized audit logging, monitoring, backups and tested recovery.
- Data classification, retention and deletion policies.
- Vendor access control and time-bounded approvals.
- Security review and acceptance testing before each site onboarding.

## 7. Standards alignment

Use these as design references, not as a claim of certification:
- ISA-95 for enterprise/control-system integration boundaries and terminology.
- ISO 55000 family for asset-management concepts.
- ISO 50001 for energy-management practices.
- ISO 14224 for equipment reliability and maintenance data taxonomy.

## 8. Implementation sequence

1. Confirm the legal organization chart, sites, data owners and system inventory.
2. Agree a holding-wide data dictionary and KPI catalog.
3. Select one pilot site and a small set of non-sensitive read-only indicators.
4. Complete OT/IT architecture, threat assessment, vendor review and acceptance tests.
5. Build the integration and data-quality pipeline; validate reconciliations with source owners.
6. Pilot dashboards and exception workflows with authorized users.
7. Expand company by company after operational, security and governance sign-off.

## 9. Current demo limitations

The current application is a static front-end hosted on GitHub Pages. Values are simulated. The period selector changes the displayed period label only; it does not query historical data. CSV exports are client-side exports of the visible sample tables. No user authentication, database, API, alert delivery, or live source integration is implemented.
