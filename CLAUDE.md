# Chinook Power — working agreement (Claude Code / agents)

Group 5's shared rules for AI-assisted work. All three of us use Claude Code. Keep this file the
single source of truth and update it as conventions change. (`AGENTS.md` points here.)

## Core rule: humans write the consequential code

- **We hand-write the consequential code ourselves** — schema, ingestion/transform pipelines,
  API, frontend logic, infra implementation. This is a learning project; the point is to learn
  the parts, not to receive a finished repo.
- **Claude Code scaffolds and owns all testing** — repo structure, boilerplate (READMEs, config),
  and the full test suite + CI. Ask CC to write and maintain tests, not the consequential code.
- When in doubt: if it's a meaningful design or implementation decision, a human writes it.

Using CC for **syntax, boilerplate, and scaffolding is fine anywhere** — the line is **original
logic and consequential decisions**, which a human writes. (How much each teammate leans on CC for
syntax is up to them; the logic being original is the shared rule.)

## Ownership

| Area | Owner |
|---|---|
| `db/` (operational Postgres) | Noah |
| `ingestion/`, `orchestration/` | Melody (GitHub: ClippyCat) |
| `transform/` + Grafana dashboards | Altesse |
| `api/`, `frontend/`, `grafana/` provisioning (DSGN dual-use) | shared |
| `infra/` (Azure) | Noah |

## Conventions

- Money and volumes are **`NUMERIC`, never floating point**.
- Schema changes go through **dbmate migrations** (`make db-new name=...`); never hand-edit
  `db/schema.sql` — it is regenerated (and written by the container as root).
- One layer per top-level dir; keep cross-layer coupling behind the database contract.
- Branch + PR into `main`; CI (Postgres → migrate → pytest) must pass before merge. Full workflow
  (branch naming, Conventional Commits, squash merge, review) in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Per-folder CLAUDE.md + self-maintenance

Each major folder (`db/`, `ingestion/`, `transform/`, `orchestration/`, `grafana/`, `api/`,
`frontend/`, `infra/`) has its own `CLAUDE.md` with conventions specific to that layer. Read the
one for the folder you're working in, plus this root file.

**These files are self-maintaining.** Whenever a convention, ownership, command, or load-bearing
fact in a folder changes, update that folder's `CLAUDE.md` (and this root file if it's a
repo-wide rule) in the same change — automatically, without being asked. Keep them terse and true;
a stale rule is worse than none.

## Decision log

All non-trivial decisions and their tradeoffs go in [`docs/decisions.md`](docs/decisions.md).
When we make a call worth remembering (an architecture choice, a rejected alternative, an accepted
gap), append an entry there in the same change — automatically. Check it before re-litigating a
settled decision.

See `docs/` for the ERD and normalization rationale, and `db/README.md` for the migration flow.
