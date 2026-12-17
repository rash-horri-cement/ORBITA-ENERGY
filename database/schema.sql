-- Proposed PostgreSQL schema; reference only, not deployed.
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE TABLE companies(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),code varchar(40) UNIQUE NOT NULL,name_fa varchar(200) NOT NULL,name_en varchar(200),company_type varchar(40) NOT NULL CHECK(company_type IN('holding','operating','shared_service','trading')),is_active boolean NOT NULL DEFAULT true,created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE sites(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid NOT NULL REFERENCES companies(id),code varchar(40) NOT NULL,name varchar(200) NOT NULL,country_code char(2),timezone varchar(80) NOT NULL DEFAULT 'Asia/Tehran',is_active boolean NOT NULL DEFAULT true,UNIQUE(company_id,code));
CREATE TABLE units(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),site_id uuid NOT NULL REFERENCES sites(id),code varchar(40) NOT NULL,name varchar(200) NOT NULL,process_area varchar(100),is_active boolean NOT NULL DEFAULT true,UNIQUE(site_id,code));
CREATE TABLE assets(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),unit_id uuid NOT NULL REFERENCES units(id),parent_asset_id uuid REFERENCES assets(id),asset_tag varchar(80) UNIQUE NOT NULL,name varchar(200) NOT NULL,asset_class varchar(80),criticality varchar(20) NOT NULL DEFAULT 'medium' CHECK(criticality IN('low','medium','high','critical')),status varchar(30) NOT NULL DEFAULT 'unknown' CHECK(status IN('running','standby','stopped','maintenance','unknown')));
CREATE TABLE products(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid NOT NULL REFERENCES companies(id),product_code varchar(60) NOT NULL,name varchar(200) NOT NULL,base_unit varchar(24) NOT NULL,is_active boolean NOT NULL DEFAULT true,UNIQUE(company_id,product_code));
CREATE TABLE production_records(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),unit_id uuid NOT NULL REFERENCES units(id),product_id uuid NOT NULL REFERENCES products(id),period_start timestamptz NOT NULL,period_end timestamptz NOT NULL,quantity numeric(20,6) NOT NULL CHECK(quantity>=0),unit_code varchar(24) NOT NULL,record_status varchar(20) NOT NULL DEFAULT 'validated' CHECK(record_status IN('draft','validated','rejected')),source_system varchar(60) NOT NULL,source_record_id varchar(120),quality_status varchar(20) NOT NULL DEFAULT 'unknown',created_at timestamptz NOT NULL DEFAULT now(),CHECK(period_end>period_start),UNIQUE(source_system,source_record_id));
CREATE INDEX idx_production_unit_period ON production_records(unit_id,period_start DESC);
CREATE TABLE quality_results(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),production_record_id uuid NOT NULL REFERENCES production_records(id) ON DELETE CASCADE,parameter_code varchar(60) NOT NULL,parameter_name varchar(120) NOT NULL,numeric_value numeric(20,8),text_value text,unit_code varchar(24),specification_min numeric(20,8),specification_max numeric(20,8),result_status varchar(20) NOT NULL DEFAULT 'unknown' CHECK(result_status IN('pass','fail','review','unknown')),sampled_at timestamptz NOT NULL,CHECK(numeric_value IS NOT NULL OR text_value IS NOT NULL));
CREATE TABLE energy_readings(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),unit_id uuid NOT NULL REFERENCES units(id),asset_id uuid REFERENCES assets(id),carrier_code varchar(40) NOT NULL,period_start timestamptz NOT NULL,period_end timestamptz NOT NULL,consumption numeric(20,8) NOT NULL CHECK(consumption>=0),unit_code varchar(24) NOT NULL,source_system varchar(60) NOT NULL,source_record_id varchar(120),quality_code varchar(20) NOT NULL DEFAULT 'good',CHECK(period_end>period_start),UNIQUE(source_system,source_record_id));
CREATE INDEX idx_energy_unit_period ON energy_readings(unit_id,period_start DESC);
CREATE TABLE work_orders(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),asset_id uuid NOT NULL REFERENCES assets(id),work_order_code varchar(80) UNIQUE NOT NULL,work_type varchar(30) NOT NULL CHECK(work_type IN('preventive','corrective','inspection','overhaul')),priority varchar(20) NOT NULL DEFAULT 'medium' CHECK(priority IN('low','medium','high','critical')),status varchar(30) NOT NULL DEFAULT 'open' CHECK(status IN('open','planned','in_progress','on_hold','completed','cancelled')),planned_start timestamptz,actual_start timestamptz,completed_at timestamptz,description text,source_system varchar(60) NOT NULL);
CREATE INDEX idx_work_orders_asset_status ON work_orders(asset_id,status);
CREATE TABLE projects(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid NOT NULL REFERENCES companies(id),project_code varchar(60) NOT NULL,name varchar(240) NOT NULL,status varchar(30) NOT NULL DEFAULT 'planned' CHECK(status IN('planned','active','at_risk','on_hold','completed','cancelled')),planned_progress numeric(5,2) CHECK(planned_progress BETWEEN 0 AND 100),actual_progress numeric(5,2) CHECK(actual_progress BETWEEN 0 AND 100),planned_start date,planned_finish date,owner_role varchar(100),UNIQUE(company_id,project_code));
CREATE TABLE shipments(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid NOT NULL REFERENCES companies(id),shipment_code varchar(80) UNIQUE NOT NULL,product_id uuid REFERENCES products(id),destination_country char(2),quantity numeric(20,6) NOT NULL CHECK(quantity>=0),unit_code varchar(24) NOT NULL,incoterm varchar(10),planned_departure timestamptz,actual_departure timestamptz,status varchar(30) NOT NULL DEFAULT 'planned' CHECK(status IN('planned','documentation','ready','in_transit','delivered','delayed','cancelled')));
CREATE TABLE alerts(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid REFERENCES companies(id),site_id uuid REFERENCES sites(id),unit_id uuid REFERENCES units(id),asset_id uuid REFERENCES assets(id),alert_code varchar(80) NOT NULL,severity varchar(20) NOT NULL CHECK(severity IN('info','warning','major','critical')),status varchar(20) NOT NULL DEFAULT 'open' CHECK(status IN('open','acknowledged','resolved','closed')),title varchar(240) NOT NULL,details text,occurred_at timestamptz NOT NULL,acknowledged_at timestamptz,closed_at timestamptz,source_system varchar(60) NOT NULL,owner_role varchar(80),due_at timestamptz,action_status varchar(20) NOT NULL DEFAULT 'unassigned' CHECK(action_status IN('unassigned','assigned','in_progress','blocked','resolved','closed')),acknowledged_by varchar(160),resolution_note text,closed_by varchar(160),escalation_level smallint NOT NULL DEFAULT 0 CHECK(escalation_level BETWEEN 0 AND 3),updated_at timestamptz NOT NULL DEFAULT now(),CHECK(action_status NOT IN('resolved','closed') OR resolution_note IS NOT NULL));
CREATE INDEX idx_alerts_open_time ON alerts(status,occurred_at DESC);
CREATE INDEX idx_alerts_action_due ON alerts(action_status,due_at) WHERE action_status NOT IN('resolved','closed');
CREATE INDEX idx_alerts_owner_status ON alerts(owner_role,action_status,occurred_at DESC);
CREATE TABLE kpi_observations(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid REFERENCES companies(id),site_id uuid REFERENCES sites(id),unit_id uuid REFERENCES units(id),kpi_code varchar(80) NOT NULL,period_start timestamptz NOT NULL,period_end timestamptz NOT NULL,actual_value numeric(20,8) NOT NULL,target_value numeric(20,8),unit_code varchar(24) NOT NULL,calculation_version varchar(40) NOT NULL,quality_code varchar(20) NOT NULL DEFAULT 'good',source_lineage jsonb NOT NULL DEFAULT '{}'::jsonb,CHECK(period_end>period_start));
CREATE INDEX idx_kpi_scope_period ON kpi_observations(kpi_code,period_start DESC);
-- Aggregate workforce data only; no employee-level personal records.
CREATE TABLE workforce_observations(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),company_id uuid NOT NULL REFERENCES companies(id),site_id uuid REFERENCES sites(id),period_start timestamptz NOT NULL,period_end timestamptz NOT NULL,function_code varchar(60) NOT NULL,planned_headcount integer CHECK(planned_headcount IS NULL OR planned_headcount>=0),present_headcount integer CHECK(present_headcount IS NULL OR present_headcount>=0),open_requests integer NOT NULL DEFAULT 0 CHECK(open_requests>=0),CHECK(period_end>period_start));
CREATE TABLE app_users(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),identity_provider varchar(80) NOT NULL,subject_id varchar(200) NOT NULL,display_name varchar(200),is_active boolean NOT NULL DEFAULT true,created_at timestamptz NOT NULL DEFAULT now(),UNIQUE(identity_provider,subject_id));
CREATE TABLE roles(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),role_code varchar(60) UNIQUE NOT NULL,description varchar(240) NOT NULL);
CREATE TABLE role_permissions(role_id uuid NOT NULL REFERENCES roles(id) ON DELETE CASCADE,permission_code varchar(80) NOT NULL,PRIMARY KEY(role_id,permission_code));
-- NULL company_id + NULL site_id means holding-wide scope; site scope must belong to its company.
CREATE TABLE user_role_scopes(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),user_id uuid NOT NULL REFERENCES app_users(id) ON DELETE CASCADE,role_id uuid NOT NULL REFERENCES roles(id) ON DELETE CASCADE,company_id uuid REFERENCES companies(id),site_id uuid REFERENCES sites(id),CHECK(site_id IS NULL OR company_id IS NOT NULL));
CREATE UNIQUE INDEX uq_user_role_global ON user_role_scopes(user_id,role_id) WHERE company_id IS NULL AND site_id IS NULL;
CREATE UNIQUE INDEX uq_user_role_company ON user_role_scopes(user_id,role_id,company_id) WHERE company_id IS NOT NULL AND site_id IS NULL;
CREATE UNIQUE INDEX uq_user_role_site ON user_role_scopes(user_id,role_id,site_id) WHERE site_id IS NOT NULL;
CREATE INDEX idx_user_role_scope_user ON user_role_scopes(user_id);
-- Canonical role catalog and permission matrix; assignments are created only by authorized administrators.
INSERT INTO roles(role_code,description) VALUES
('holding_admin','Holding-wide executive read access'),
('company_manager','Company-level management read access'),
('operations','Operations and production read access'),
('maintenance','Asset and maintenance read access'),
('commerce','Trade and shipment read access'),
('people_analyst','Aggregate workforce read access'),
('auditor','Read-only audit and KPI access')
ON CONFLICT(role_code) DO NOTHING;
INSERT INTO role_permissions(role_id,permission_code)
SELECT r.id,p.permission_code FROM roles r
CROSS JOIN (VALUES
('holding_admin','org:read'),('holding_admin','production:read'),('holding_admin','alerts:read'),
('holding_admin','assets:read'),('holding_admin','energy:read'),('holding_admin','maintenance:read'),
('holding_admin','projects:read'),('holding_admin','commerce:read'),('holding_admin','people:read'),('holding_admin','kpis:read'),
('company_manager','org:read'),('company_manager','production:read'),('company_manager','alerts:read'),
('company_manager','assets:read'),('company_manager','energy:read'),('company_manager','maintenance:read'),
('company_manager','projects:read'),('company_manager','commerce:read'),('company_manager','people:read'),('company_manager','kpis:read'),
('operations','org:read'),('operations','production:read'),('operations','quality:read'),('operations','energy:read'),('operations','alerts:read'),('operations','assets:read'),
('maintenance','org:read'),('maintenance','assets:read'),('maintenance','maintenance:read'),('maintenance','alerts:read'),
('commerce','org:read'),('commerce','commerce:read'),('commerce','kpis:read'),
('people_analyst','org:read'),('people_analyst','people:read'),
('auditor','org:read'),('auditor','kpis:read'),('auditor','alerts:read')
) AS p(role_code,permission_code)
WHERE r.role_code=p.role_code
ON CONFLICT(role_id,permission_code) DO NOTHING;
CREATE TABLE audit_events(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),actor_user_id uuid REFERENCES app_users(id),action varchar(80) NOT NULL,resource_type varchar(80) NOT NULL,resource_id varchar(120),occurred_at timestamptz NOT NULL DEFAULT now(),request_id varchar(120),source_ip inet,outcome varchar(20) NOT NULL CHECK(outcome IN('success','denied','failure')),metadata jsonb NOT NULL DEFAULT '{}'::jsonb);
CREATE INDEX idx_audit_time ON audit_events(occurred_at DESC);
CREATE TABLE ingestion_runs(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),source_system varchar(60) NOT NULL,started_at timestamptz NOT NULL,finished_at timestamptz,status varchar(20) NOT NULL CHECK(status IN('running','succeeded','partial','failed')),rows_received bigint NOT NULL DEFAULT 0 CHECK(rows_received>=0),rows_accepted bigint NOT NULL DEFAULT 0 CHECK(rows_accepted>=0),rows_rejected bigint NOT NULL DEFAULT 0 CHECK(rows_rejected>=0),error_summary text);

-- Asset reliability: failure history (baseline schema).
-- Additive, re-runnable failure history for asset reliability.
CREATE TABLE IF NOT EXISTS failure_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id uuid NOT NULL REFERENCES assets(id),
    work_order_id uuid REFERENCES work_orders(id),
    failure_code varchar(80) NOT NULL,
    failure_mode varchar(160) NOT NULL,
    failure_class varchar(30) NOT NULL DEFAULT 'other'
        CHECK (failure_class IN ('mechanical','electrical','instrumentation','control','process','structural','other')),
    severity varchar(20) NOT NULL DEFAULT 'medium'
        CHECK (severity IN ('low','medium','high','critical')),
    failure_status varchar(20) NOT NULL DEFAULT 'open'
        CHECK (failure_status IN ('open','contained','repaired','verified','closed')),
    detected_at timestamptz NOT NULL,
    downtime_start timestamptz,
    downtime_end timestamptz,
    production_impact numeric(20,6) CHECK (production_impact IS NULL OR production_impact >= 0),
    impact_unit varchar(24),
    root_cause_category varchar(100),
    corrective_action text,
    source_system varchar(60) NOT NULL,
    source_record_id varchar(120),
    record_status varchar(20) NOT NULL DEFAULT 'validated'
        CHECK (record_status IN ('draft','validated','rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (downtime_end IS NULL OR downtime_start IS NOT NULL),
    CHECK (downtime_end IS NULL OR downtime_end >= downtime_start),
    UNIQUE (source_system, source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_failure_events_asset_detected
    ON failure_events(asset_id, detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_failure_events_status_severity
    ON failure_events(failure_status, severity, detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_failure_events_work_order
    ON failure_events(work_order_id) WHERE work_order_id IS NOT NULL;

-- Preventive maintenance plan register (baseline schema).
-- Additive, re-runnable preventive maintenance plan register.
CREATE TABLE IF NOT EXISTS maintenance_plans (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 plan_code varchar(80) NOT NULL UNIQUE,
 asset_id uuid NOT NULL REFERENCES assets(id),
 strategy varchar(24) NOT NULL CHECK (strategy IN ('time_based','usage_based','condition_based','inspection','rcm')),
 interval_days integer CHECK (interval_days IS NULL OR interval_days > 0),
 interval_operating_hours numeric(12,2) CHECK (interval_operating_hours IS NULL OR interval_operating_hours > 0),
 last_completed_at timestamptz,
 next_due_at timestamptz,
 grace_days integer NOT NULL DEFAULT 0 CHECK (grace_days >= 0),
 priority varchar(20) NOT NULL DEFAULT 'medium' CHECK (priority IN ('low','medium','high','critical')),
 task_description text NOT NULL,
 owner_role varchar(80) NOT NULL,
 is_active boolean NOT NULL DEFAULT true,
 source_system varchar(60) NOT NULL,
 source_record_id varchar(120),
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK (interval_days IS NOT NULL OR interval_operating_hours IS NOT NULL),
 UNIQUE (source_system, source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_maintenance_plans_asset_active ON maintenance_plans(asset_id, is_active);
CREATE INDEX IF NOT EXISTS idx_maintenance_plans_due ON maintenance_plans(next_due_at) WHERE is_active = true;


-- Asset FMEA register (baseline schema).
-- Additive, re-runnable FMEA register for asset failure modes.
CREATE TABLE IF NOT EXISTS asset_fmea (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), asset_id uuid NOT NULL REFERENCES assets(id),
 fmea_code varchar(80) NOT NULL UNIQUE, failure_mode varchar(200) NOT NULL, failure_effect text NOT NULL,
 potential_cause text, existing_controls text,
 severity smallint NOT NULL CHECK(severity BETWEEN 1 AND 10),
 occurrence smallint NOT NULL CHECK(occurrence BETWEEN 1 AND 10),
 detection smallint NOT NULL CHECK(detection BETWEEN 1 AND 10),
 rpn integer GENERATED ALWAYS AS (severity*occurrence*detection) STORED,
 recommended_action text, owner_role varchar(80), target_date date,
 action_status varchar(24) NOT NULL DEFAULT 'identified' CHECK(action_status IN('identified','planned','in_progress','implemented','verified','accepted')),
 residual_severity smallint CHECK(residual_severity IS NULL OR residual_severity BETWEEN 1 AND 10),
 residual_occurrence smallint CHECK(residual_occurrence IS NULL OR residual_occurrence BETWEEN 1 AND 10),
 residual_detection smallint CHECK(residual_detection IS NULL OR residual_detection BETWEEN 1 AND 10),
 residual_rpn integer GENERATED ALWAYS AS (CASE WHEN residual_severity IS NOT NULL AND residual_occurrence IS NOT NULL AND residual_detection IS NOT NULL THEN residual_severity*residual_occurrence*residual_detection ELSE NULL END) STORED,
 approved_by varchar(160), source_system varchar(60) NOT NULL, source_record_id varchar(120),
 record_status varchar(20) NOT NULL DEFAULT 'validated' CHECK(record_status IN('draft','validated','rejected')),
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK((residual_severity IS NULL AND residual_occurrence IS NULL AND residual_detection IS NULL) OR (residual_severity IS NOT NULL AND residual_occurrence IS NOT NULL AND residual_detection IS NOT NULL)),
 UNIQUE(source_system,source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_asset_fmea_asset_status ON asset_fmea(asset_id,action_status);
CREATE INDEX IF NOT EXISTS idx_asset_fmea_rpn ON asset_fmea(rpn DESC);
