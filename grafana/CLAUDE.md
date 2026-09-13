# grafana/ — conventions

Dashboards (live exposure + historical margin), also the panels `frontend/` embeds. Owner: **shared**. STUB.

## Rules
- **Dashboards + data sources are provisioned as code** in `provisioning/` (version-controlled), not
  click-configured in the UI.
- Grafana connects to Postgres (and later the warehouse) directly for its own charts.
- The `frontend/` embeds these panels; every embedded panel needs a native accessible equivalent
  (see `../frontend/CLAUDE.md`).

See root `CLAUDE.md` and `../docs/decisions.md` (D9).
**Self-maintaining:** update this file automatically whenever a `grafana/` convention changes.
