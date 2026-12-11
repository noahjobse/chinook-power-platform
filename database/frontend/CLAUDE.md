# frontend/ — conventions

Designed, accessible web app (DSGN 4000 deliverable) that embeds Grafana. Owner: **shared**. STUB.

## Rules
- **Accessibility is the point of the course.** Semantic HTML, keyboard-navigable, WCAG-minded.
  Built from scratch, **no Figma** (a teammate uses a screen reader).
- Never rely on an embedded Grafana iframe alone for meaning — pair every panel with a native
  accessible equivalent (table / text summary) fed by `../api/`.
- Consequential UI code is hand-written; Claude Code scaffolds + writes the tests.

See root `CLAUDE.md` and `../docs/decisions.md` (D9).
**Self-maintaining:** update this file automatically whenever a `frontend/` convention changes.
