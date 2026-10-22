# GL1 Lab 1 — demo walkthrough (for Sam)

The deliverable is one Figma file with 5 pages, demonstrated live. Sam grades four things,
/20 each: Flow & states, Design system, Responsive prototype, Accessibility.
Sam picks who presents each part, so every member must know the whole file.

Graded in Figma. The clickable source today is the HTML prototype in `prototype/app/`
(fully navigable, responsive). If the Figma port is not finished, demo the HTML; the flow is
the same.

## The 5 pages
| Page | What it is | Status |
|---|---|---|
| 1. Cover | Team, task, who did what, sources, AI disclosure | content below |
| 2. Flow & States | One diagram: main path + error + recovery, arrows labelled | states built as screens; diagram pending |
| 3. Design System | Tokens, text styles, components + variants | `app/design-system.html` |
| 4. Prototype | The task as clickable screens, mobile + desktop | `app/states/01-08` |
| 5. Accessibility | Focus order, labels, contrast, larger text, alt text, one fix | build sheet Page 5 |

## Opening (30 sec)
"We're Merit Order. Our system is an exposure desk for a retail electricity provider. The one
task we prototyped is sending a curtailment notice, the highest-stakes action, because it is an
irreversible message to a real business."

## 1. Flow & states (/20)
Open the Flow page. Show the main path (01 alert -> 02/03 compose -> 04 confirm -> 05 sending
-> 07 sent), the error branch (-> 06), and recovery (06 -> fix -> 07, and 07 -> recall -> 08).
Point at the trigger on each arrow. Call out that 06 keeps the typed values.
Say: "Every arrow has a trigger, and the error state keeps what the user typed."

## 2. Design system (/20)
Open the Design System page. Show primitives -> semantic tokens (point at one mapping), text
styles, then the Button variants (default / hover / focus / disabled / loading) and Field
(default / focus / error). Flip to screen 03 to show the same components in use.
Say: "Two-layer variables, one component set, used on every screen, no detached copies."

## 3. Responsive prototype (/20)
Open the Prototype. Click the full task through on desktop (01 -> ... -> 08), then resize to
390 on one screen to show it adapts (columns stack). Hit the error (06) showing kept values,
and the loading button (05).
Say: "The whole task, including error and recovery, clicks through at both sizes; the layout
adapts, not just shrinks."

## 4. Accessibility (/20)
Open the Accessibility page. Show focus order (numbered on 02), labels, non-colour cues
(error = icon + word + colour), contrast screenshots, the larger-text frame, text alternatives
(the exposure sparkline + the level-bar meter, both with alt), and the before/after fix (the
meter, tested on NVDA).
Say: "Every check is on our own screens, and the fix was verified on a screen reader."

## Cover page — contributions (done 2026-10-09)
Honest contribution log. Final wording for submission is the team's call.

- **Noah Jobse** — design system (tokens, text styles, components, confirm dialog), the Design
  System page, screens 05 / 06 / 08 (the error + recovery branch), the click-navigation wiring
  (`app.js`), and the exposure sparkline on 01.
- **Melody Shih** — the full Accessibility page (focus order, labels and names, non-colour cues,
  contrast results, larger text, text alternatives) and the before/after fix verified on NVDA;
  also reviewed and fixed accessibility issues on the other members' screens.
- **Nathan Woyessa** — screens 01, 03, 04, 07 (the happy path). Flow diagram pending.
- **Altesse Imena** — no contribution to this lab. His assigned error + recovery screens
  (05 / 06 / 08) were completed by Noah.

## Sources + AI disclosure (for the Cover)
- Sources: Figma Education; WCAG 2.2 AA; GC Design System (Government of Canada,
  design-system.canada.ca; error summary and disabled-button guidance); icon glyphs are Unicode characters (no third-party icon set).
- AI assistance: Claude (Anthropic) was used to scaffold the design system and build sheet,
  draft screens, and wire navigation. The team reviewed every value, verified the screens, and
  Melody confirmed accessibility on a screen reader. Invented data only.
