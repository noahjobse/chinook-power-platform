# Merit Order, DSGN 4000

UI/UX project for a retail electricity **exposure desk** (Chinook Power, a hypothetical Alberta
retailer). Team Merit Order: Noah Jobse, Melody Shih, Altesse Imena, Nathan Woyessa.

The desk where a desk operator triages hourly exposure alerts and either dismisses one (with a
recorded reason) or escalates it into a curtailment notice.

## Structure

- `a1/` — Assignment 1: Product and UI System Framing (working files)
- `docs/` — gate contract and shared references
- `prototype/` — GL1 build sheet and working files (`GL1-BUILD-SHEET.md`)

## Conventions

- Brightspace submissions are the exported Word/PDF; this repo tracks the working files.
- GL1 Lab 1 is graded as a Figma file (built from `prototype/GL1-BUILD-SHEET.md`). An optional
  accessible HTML/CSS + backend web app is the bonus extension, same task and design tokens.

## Bonus extension: full web app

The same primary task (**send a curtailment notice**) as a working full-stack app: a frontend
that matches the Figma screens, plus a backend that validates on the server and saves to a
database. Invented (synthetic) data only.

**Stack:** Python standard library only (`http.server` + `sqlite3`). No pip, no npm.

- `prototype/server.py` — serves the frontend and a JSON API; validates each notice
  server-side and stores it in a SQLite database (`prototype/notices.db`, created on first run).
- `prototype/app/notice.html` — the working form. Reuses `app/styles/` (the same design-token
  CSS variables as the Figma variables), responsive at 390 px and 1440 px.

### Run

```bash
cd prototype
python3 server.py        # needs Python 3; no dependencies to install
```

Then open <http://localhost:8100> (set `PORT` to change it).

### Try the real states

1. The email field starts blank. Click **Review and send**: the button shows its **loading**
   state, then the server rejects it with a **validation error** shown next to the Contact email
   field, and your typed reason and window are **kept**.
2. Add an email (for example `ops@northsidelogistics.example`) and send again: you get the
   **success** state, a record id, and the notice appears under "Saved to the database"
   (read back from SQLite via `GET /api/notices`).

### API

- `POST /api/notices` — body `{site, business, email, reason, window}`. Returns `201 {ok, id,
  record}` on success, or `400 {ok:false, errors:{field: message}}` when server validation fails.
- `GET /api/notices` — the most recent saved notices (proves database persistence).

### What is and is not finished

- Done: server-side validation, SQLite persistence, loading/error/success states, labels and
  non-colour error cues, keyboard-usable native controls, visible focus, errors tied to fields.
- Not done (out of scope for the bonus): authentication, the 60-second recall as a server
  action, and the alert-triage screens (the Figma prototype covers the full flow).

## Exposure assistant (final presentation demo)

A live assistant on top of the same server: `prototype/app/assistant.html`. A real Claude call
(`claude-sonnet-5-5`) answers questions about a small alerts table; every state change is decided in
server code (`prototype/assistant.py`), not by the model: a notice needs operator approval and can be
undone for 30 seconds, customer replies are fenced as untrusted text, and a model failure shows a
way forward.

    # one time: put your key in prototype/.env (gitignored): ANTHROPIC_API_KEY=...
    cd prototype && python3 server.py        # then open http://localhost:8100/assistant.html
    python3 -m unittest discover -s tests    # 24 tests, no network or key needed

Demo controls on the page: "simulate the model being down" and "Reset demo data" (run Reset before each rehearsal).
