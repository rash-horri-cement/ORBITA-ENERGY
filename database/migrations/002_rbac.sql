-- Migration 002: database-backed roles and scoped assignments.
-- Apply once to an existing database after a backup and change approval.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS role_permissions(
  role_id uuid NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  permission_code varchar(80) NOT NULL,
  PRIMARY KEY(role_id, permission_code)
);

ALTER TABLE user_role_scopes DROP CONSTRAINT IF EXISTS user_role_scopes_pkey;
ALTER TABLE user_role_scopes ADD COLUMN IF NOT EXISTS id uuid DEFAULT gen_random_uuid();
UPDATE user_role_scopes SET id=gen_random_uuid() WHERE id IS NULL;
ALTER TABLE user_role_scopes ALTER COLUMN id SET NOT NULL;
ALTER TABLE user_role_scopes ALTER COLUMN company_id DROP NOT NULL;
ALTER TABLE user_role_scopes ALTER COLUMN site_id DROP NOT NULL;
ALTER TABLE user_role_scopes ADD CONSTRAINT user_role_scopes_pkey PRIMARY KEY(id);
DO $rbac$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_constraint
    WHERE conname = 'user_role_scopes_site_requires_company'
      AND conrelid = 'user_role_scopes'::regclass
  ) THEN
    ALTER TABLE user_role_scopes ADD CONSTRAINT user_role_scopes_site_requires_company
      CHECK(site_id IS NULL OR company_id IS NOT NULL);
  END IF;
END $rbac$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_user_role_global ON user_role_scopes(user_id,role_id) WHERE company_id IS NULL AND site_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_user_role_company ON user_role_scopes(user_id,role_id,company_id) WHERE company_id IS NOT NULL AND site_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_user_role_site ON user_role_scopes(user_id,role_id,site_id) WHERE site_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_user_role_scope_user ON user_role_scopes(user_id);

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

COMMIT;
