#!/usr/bin/env bash
# Build the warehouse locally (source tables live here), then copy ONLY the warehouse schema to Neon.
# The Neon connection string is read from a hidden prompt: it is never echoed, saved or put in an argument.
# Run from the repo root:  bash Phase4_Analytics_Cloud/Cloud_Deployment/load_to_neon.sh
set -euo pipefail
P=Phase4_Analytics_Cloud
lpsql() { docker compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -q -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"' -- "$@"; }

echo "== 1. Local source data"
make up >/dev/null
make db-migrate >/dev/null
sites=$(lpsql -At -c "select count(*) from site" 2>/dev/null || echo 0)
if [ "${sites:-0}" -lt 700 ]; then make venv >/dev/null; make load SITES=700 YEARS=1; fi
echo "sites: $(lpsql -At -c 'select count(*) from site')"

echo "== 2. Build and check the warehouse locally"
lpsql -f - < $P/Warehouse_Schema/01_warehouse.sql
lpsql -f - < $P/ETL/02_etl.sql | tail -15
lpsql < $P/Warehouse_Schema/warehouse_checks.sql
echo "-- LOCAL baseline"; lpsql < $P/Cloud_Deployment/check_query.sql

echo "== 3. Neon"
[ -n "${NEON_URL:-}" ] || { read -r -s -p "Paste the Neon connection string (hidden), then Enter: " NEON_URL </dev/tty; echo; }
export NEON_URL
npsql() { docker run --rm -i --network host -e NEON_URL postgres:17-alpine sh -c 'psql -v ON_ERROR_STOP=1 -q "$NEON_URL" "$@"' -- "$@"; }
echo "Neon version:"; npsql -At -c "select version()"
npsql -c "DROP SCHEMA IF EXISTS warehouse CASCADE"
docker compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -n warehouse --no-owner --no-privileges' | npsql
echo "== 4. Neon baseline (must equal LOCAL baseline)"
npsql < $P/Cloud_Deployment/check_query.sql
echo "Neon size:"; npsql -At -c "select pg_size_pretty(pg_database_size(current_database()))"
echo "DONE"
