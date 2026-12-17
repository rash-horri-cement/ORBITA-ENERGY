-- Additive, re-runnable FMEA register for asset failure modes.
CREATE TABLE IF NOT EXISTS asset_fmea (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id uuid NOT NULL REFERENCES assets(id),
    fmea_code varchar(80) NOT NULL UNIQUE,
    failure_mode varchar(200) NOT NULL,
    failure_effect text NOT NULL,
    potential_cause text,
    existing_controls text,
    severity smallint NOT NULL CHECK (severity BETWEEN 1 AND 10),
    occurrence smallint NOT NULL CHECK (occurrence BETWEEN 1 AND 10),
    detection smallint NOT NULL CHECK (detection BETWEEN 1 AND 10),
    rpn integer GENERATED ALWAYS AS (severity * occurrence * detection) STORED,
    recommended_action text,
    owner_role varchar(80),
    target_date date,
    action_status varchar(24) NOT NULL DEFAULT 'identified'
      CHECK (action_status IN ('identified','planned','in_progress','implemented','verified','accepted')),
    residual_severity smallint CHECK (residual_severity IS NULL OR residual_severity BETWEEN 1 AND 10),
    residual_occurrence smallint CHECK (residual_occurrence IS NULL OR residual_occurrence BETWEEN 1 AND 10),
    residual_detection smallint CHECK (residual_detection IS NULL OR residual_detection BETWEEN 1 AND 10),
    residual_rpn integer GENERATED ALWAYS AS (
      CASE WHEN residual_severity IS NOT NULL AND residual_occurrence IS NOT NULL AND residual_detection IS NOT NULL
      THEN residual_severity * residual_occurrence * residual_detection ELSE NULL END
    ) STORED,
    approved_by varchar(160),
    source_system varchar(60) NOT NULL,
    source_record_id varchar(120),
    record_status varchar(20) NOT NULL DEFAULT 'validated'
      CHECK (record_status IN ('draft','validated','rejected')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK ((residual_severity IS NULL AND residual_occurrence IS NULL AND residual_detection IS NULL)
        OR (residual_severity IS NOT NULL AND residual_occurrence IS NOT NULL AND residual_detection IS NOT NULL)),
    UNIQUE (source_system, source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_asset_fmea_asset_status ON asset_fmea(asset_id, action_status);
CREATE INDEX IF NOT EXISTS idx_asset_fmea_rpn ON asset_fmea(rpn DESC);
