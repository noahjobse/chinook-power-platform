# A3 team briefs (paste to each member)

Feature: recall-window countdown on the Sent screen (GL2 finding F-09). The feature is already
built in the prototype (`07-sent.html`, `07-recall-failed.html`, `08-recalled.html`). The full
spec is in `a3/SPECIFICATION.md`; each person fills their own section there and writes their own
Individual Decision Record (150–250 words) to the individual folder.

---

## Melody — Section 6 (Annotate controls + contrast)

Your A2 accessibility work feeds this directly. In `a3/SPECIFICATION.md` §6:
- Add a numbered note card beside every control on the recall path, at 390 and 1440: the Recall
  notice button, the countdown chip, the "Recall window open" banner (role="group"), and the live
  region (role="status", aria-live="polite"). Each card: element/role, name, keys, state, focus next.
- Never show a state by colour alone (note that the expiring state also changes the label to
  "left — hurry", not just the amber).
- Fill the contrast table: confirm C-07 (recall amber on panel, 4.51:1) with a Figma screenshot,
  and add the new expiring-chip text/background pair.
- Add the note "Specified in Figma, not tested in a browser".

**Your decision record:** the countdown's accessible announcement — why it announces milestones
(open, 20s left, recalling, closed) on a polite live region instead of every second, the rejected
alternative (per-second updates), and how you checked it.

---

## Altesse — Sections 3 (Data) and 7 (Web vs mobile)

Both are self-contained tables in `a3/SPECIFICATION.md`.
- **§3 Data:** list synthetic test values and the state each produces — valid (t=90), at-limit
  (t=20, t=1), invalid (t=abc/negative → default 90), very long (long business name), empty
  (no t → default). State the rules: window is a positive integer of seconds, default 90; display
  mm:ss; stored = notice id + recall outcome (logged); never stored/shown = no personal data,
  no audio/video. Use the existing placeholders (Northside Logistics Ltd, S-203, A-4821,
  CO-2026-1048).
- **§7 Web vs mobile:** fill the Aspect/Web/Mobile/Consequence table for pointer-keyboard-touch,
  long text, sticky bars, and target size (≥24×24 px, WCAG 2.5.8). States, words and limits stay
  the same on both.

**Your decision record:** the web-vs-mobile recall control — e.g. keeping the Recall button a
≥24×24 px target and clear of a sticky footer at 390 px, the rejected alternative, how you checked.

---

## Nathan — Section 4 (Acceptance criteria) + runs the retest (§9/§10)

In `a3/SPECIFICATION.md` §4, expand the starter set to 8–10 numbered criteria. Each in four parts:
given / when / then (observable) / what stays unverified. Cover the normal recall, the expiring
warning, the failed path, the window-closing, and focus. "Works correctly" is not a criterion —
two people must reach the same pass or fail. Label focus/announcement rows "specification checked,
not behaviour" (Figma can't run them).

You are also the **non-builder retester**: in §9 you run every criterion and both regression checks
on the named build, and in §10 you retest the fix the same way it was found.

**Your decision record:** how you made a time-based state (the "expiring" warning or the
"window closed" state) pass-or-fail testable by two different people — the observable you chose, the
rejected vaguer wording, how you confirmed two testers agree.
