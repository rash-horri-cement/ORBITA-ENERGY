-- ORBITA ENERGY: governed alert response lifecycle.
-- Additive and re-runnable. No alert write endpoint is introduced by this migration.
ALTER TABLE alerts
  ADD COLUMN IF NOT EXISTS owner_role varchar(80),
  ADD COLUMN IF NOT EXISTS due_at timestamptz,
  ADD COLUMN IF NOT EXISTS action_status varchar(20) NOT NULL DEFAULT 'unassigned',
  ADD COLUMN IF NOT EXISTS acknowledged_by varchar(160),
  ADD COLUMN IF NOT EXISTS resolution_note text,
  ADD COLUMN IF NOT EXISTS closed_by varchar(160),
  ADD COLUMN IF NOT EXISTS escalation_level smallint NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS updated_at timestamptz NOT NULL DEFAULT now();

DO $alert_lifecycle$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'alerts_action_status_check'
      AND conrelid = 'alerts'::regclass
  ) THEN
    ALTER TABLE alerts ADD CONSTRAINT alerts_action_status_check
      CHECK (action_status IN ('unassigned','assigned','in_progress','blocked','resolved','closed'));
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'alerts_escalation_level_check'
      AND conrelid = 'alerts'::regclass
  ) THEN
    ALTER TABLE alerts ADD CONSTRAINT alerts_escalation_level_check
      CHECK (escalation_level BETWEEN 0 AND 3);
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'alerts_resolution_state_check'
      AND conrelid = 'alerts'::regclass
  ) THEN
    ALTER TABLE alerts ADD CONSTRAINT alerts_resolution_state_check
      CHECK (
        action_status NOT IN ('resolved','closed')
        OR resolution_note IS NOT NULL
      );
  END IF;
END
$alert_lifecycle$;

CREATE INDEX IF NOT EXISTS idx_alerts_action_due
  ON alerts(action_status, due_at)
  WHERE action_status NOT IN ('resolved','closed');
CREATE INDEX IF NOT EXISTS idx_alerts_owner_status
  ON alerts(owner_role, action_status, occurred_at DESC);
