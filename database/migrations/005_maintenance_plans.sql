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
