# `api/` — Backend API (STUB)

A thin **FastAPI** service (Python, matching the stack) that exposes margin/exposure queries
over the database to the frontend. Its main reason to exist: give the accessible frontend a
**native data path** for the pieces an embedded Grafana iframe can't make screen-reader friendly
(tables, summaries, current-exposure figures).

Grafana talks to the database directly for its own charts; the frontend uses this API for the
accessible native components. Nothing built yet.
