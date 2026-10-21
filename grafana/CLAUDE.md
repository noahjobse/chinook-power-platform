# grafana/ — conventions

Dashboards (historical margin + exposure), also the panels `frontend/` embeds. Owner: provisioning
**shared**, dashboards **Altesse**. Grafana 13.2.4 (pinned in `docker-compose.yml`).

## Rules
- **Dashboards + data sources are provisioned as code** in `provisioning/` and `dashboards/`
  (version-controlled), not click-configured in the UI. Edit the JSON; UI saves are disabled.
- Grafana connects to Postgres directly as **`grafana_reader`** (SELECT only, read-only
  transactions, 30 s timeout), never as the owner login.
- Panels read the dashboard objects in `sql/dashboard_objects.sql` (materialized views +
  `dash_margin_*` functions), not `meter_reading` directly. `dash_margin_site_month(p)` must stay
  equal to query #5 at any flat price `p`; `tests/` enforces it.
- Variables interpolated into SQL use fixed choices (custom/query variables), never free text.
- After any `make load`, rerun `make grafana-setup` (materialized views are snapshots).
- The hourly panel uses **UTC** hours because the synthetic generator shapes load on UTC hours.
  If the generator moves to Alberta local time, switch `mv_plan_hour_usage` to `America/Edmonton`.
- The `frontend/` embeds these panels; every embedded panel needs a native accessible equivalent
  (see `../frontend/CLAUDE.md`).

## Commands
- `make grafana-setup` — view #7 + dashboard objects + read-only login.
- `make grafana` — start Grafana on `http://localhost:3000`.
- `make test` — includes `grafana/tests` (needs a migrated DB; loaded data optional).

See root `CLAUDE.md` and `../docs/decisions.md` (D9, D18).
**Self-maintaining:** update this file automatically whenever a `grafana/` convention changes.
