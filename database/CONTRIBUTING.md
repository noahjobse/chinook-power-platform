# Contributing

How Group 5 lands code on chinook-power. Kept simple; the conventions are enforced by CI +
branch protection so nobody has to police them.

## The rule that matters most

Humans hand-write the consequential/logic code; Claude Code scaffolds and owns the tests + CI.
See [`CLAUDE.md`](CLAUDE.md).

## Tracking work

Tasks live as GitHub Issues on the [Chinook Power board](https://github.com/users/noahjobse/projects/3),
labeled by layer and assigned to an owner. To pick up work: assign yourself an issue and move it to
In Progress. Reference the issue in your PR so it closes on merge, put `Closes #12` in the PR body.

## Workflow

1. **Branch off `main`:** `owner/short-desc` — e.g. `noah/schema`, `melody/kafka-ingest`, `altesse/dbt-dims`.
2. **Commit with [Conventional Commits](https://www.conventionalcommits.org):** `feat:`, `fix:`,
   `docs:`, `test:`, `chore:`, `refactor:`.
3. **Open a PR into `main`** and fill the template (What & why / How tested / Screenshots).
4. **CI must be green** (Postgres → dbmate migrate → pytest).
5. **One teammate approves.** The layer owner reviews their own area when they can.
6. **Squash merge** (the PR title becomes the commit, so make it a conventional-commit line), then
   delete the branch.

## Rules

- `main` is protected: no direct pushes; PR + green CI + 1 approval required.
- Log non-trivial decisions in [`docs/decisions.md`](docs/decisions.md) in the same PR.
- Never commit secrets; `.env` is gitignored.
- Schema changes go through **dbmate migrations**; never hand-edit `db/schema.sql`.

Questions → the Teams chat.
