#!/bin/sh
set -eu
: "${API_DB_PASSWORD:?API_DB_PASSWORD must be set}"
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -v ON_ERROR_STOP=1 -v api_password="$API_DB_PASSWORD" <<'SQL'
CREATE ROLE orbita_api LOGIN PASSWORD :'api_password';
GRANT CONNECT ON DATABASE orbita TO orbita_api;
GRANT USAGE ON SCHEMA public TO orbita_api;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO orbita_api;
ALTER DEFAULT PRIVILEGES FOR ROLE orbita IN SCHEMA public
  GRANT SELECT ON TABLES TO orbita_api;
SQL
