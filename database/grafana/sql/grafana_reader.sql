-- Read-only login for the Grafana data source. psql script (uses psql variables):
--   psql -v reader_password=... -f grafana/sql/grafana_reader.sql
-- `make grafana-setup` runs it with GRAFANA_DB_PASSWORD from .env.
--
-- Grafana sends dashboard SQL to Postgres as written, so its login must not be able to
-- change data. This role can only read, every transaction it opens is read-only, and a
-- runaway panel query is cancelled after 30 s.

\set ON_ERROR_STOP on

SELECT 'CREATE ROLE grafana_reader LOGIN'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'grafana_reader') \gexec

ALTER ROLE grafana_reader PASSWORD :'reader_password';
ALTER ROLE grafana_reader SET default_transaction_read_only = on;
ALTER ROLE grafana_reader SET statement_timeout = '30s';

SELECT format('GRANT CONNECT ON DATABASE %I TO grafana_reader', current_database()) \gexec
GRANT USAGE ON SCHEMA public TO grafana_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO grafana_reader;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO grafana_reader;
