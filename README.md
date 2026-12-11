# Chinook Power Platform

One repo for the Chinook Power project, a made-up Alberta electricity retailer.

- `database/` is the DBAD 4000 data platform: operational and live Postgres, a warehouse, and the market and customer data behind exposure and margin. Imported from `chinook-power`.
- `design/` is the DSGN 4000 Merit Order project: the exposure desk interface, the Exposure assistant (a live Claude call that can prepare a notice but never send one), the final presentation and the evidence behind it. Imported from `merit-order-dsgn`.

Both histories are kept. Commits from before the merge show their files at the old repo root, so use `git log --follow` or look under the original paths for older changes.

Each folder keeps its own README, `CLAUDE.md` and setup steps. Start there.

CI runs from `.github/workflows/`: `database-ci.yml` (Postgres, migrations, pytest) and `design-ci.yml` (assistant tests), each only when its folder changes.
