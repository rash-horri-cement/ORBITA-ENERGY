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
