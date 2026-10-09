# GL1 Page 5 — Accessibility (content)

Melody writes this page and a sighted teammate places it in Figma on page 5. Each section
below is one block on the canvas. Everything here was checked against the HTML in
`prototype/app/` on 2026-10-09. This replaces the draft in `GL1-BUILD-SHEET.md` Page 5,
which did not match the built screens.

Target: the lab marks **WCAG 2.2 AA**. The team's own goal is **AAA**, so both are shown, and
any AAA gap is listed as a gap, not hidden.

---

## 1. Focus order — on `M-02 Compose, empty`

Put numbered markers on every control in the order a keyboard user reaches them with Tab.
Show each control in its **focus** variant: a 2px `focus/ring` outline with a 2px offset.

| # | Control | What a screen reader announces |
|---|---|---|
| 1 | Recipient site (read-only) | "Recipient site, S-203 — Northside Logistics Ltd, read only, Locked to the site on this alert…" |
| 2 | Contact email (read-only) | "Contact email, ops@northsidelogistics.example, read only" |
| 3 | Reason for curtailment | "Reason for curtailment, star Required, edit, multi-line, A second operator should be able to act on this at handover." |
| 4 | Curtailment window | "Curtailment window, star Required, date and time" |
| 5 | Review and send | "Review and send, button" |
| 6 | Cancel | "Cancel, button" |

Decisions behind this order:
- **Review and send stays enabled** in the empty state. A disabled button gets no Tab stop,
  so a keyboard or screen reader user never finds it and can't tell why they're stuck. If it's
  pressed too early, the field errors appear instead. This follows the GOV.UK Design System,
  which advises against disabled buttons. **This needs a change to `02` (Nathan).**
- The read-only fields keep their Tab stops. That way the operator hears which business and
  site they're about to notify before typing anything, which matters for the wrong-recipient risk.
- There is no Back button on `02`, so it's not numbered. If Nathan adds one, it becomes #1
  and everything else moves down one.
- If a read-only **Business** field is added to `02` (it's on `03`), it goes between 1 and 2.
- In Chrome and Edge, the browser's date-time field has one Tab stop for each part (day,
  month, year, hour, minute). In Figma it's still one marker (#4).

## 2. Labels and names

- Every input has a visible label tied to it with `<label for>`: Recipient site, Business,
  Contact email, Reason for curtailment, Curtailment window.
- Help text is linked to its field (`aria-describedby`), so it's read straight after the label.
- **Icon-only buttons: none.** Every button on every screen has visible text (Escalate to
  curtailment notice, Review and send, Cancel, Confirm send, Recall notice, Fix and retry).
  If an icon-only button is added in Figma, it needs a name note:
  `×` = "Close dialog" · info icon = "Why this alert fired" · recall icon = "Recall notice".
- The icons inside banners (`!`, `i`, `✓`) are decorative. Each sits next to words that carry
  the meaning, so they're hidden from screen readers (`aria-hidden="true"`).

## 3. Not colour alone

| Meaning | Colour | Plus |
|---|---|---|
| Required field | red-700 | an asterisk + the word **"Required"** in the label |
| Error | red-700 | the `!` icon + the word **"Error:"** + a 2px border (not just a colour change) |
| Success | green-700 | the `✓` icon + the word **"Sent:"** |
| Recall window | amber-700 | the `!` icon + **"Recall window open"** + a countdown in words ("60 seconds remaining") |
| Alert severity (01) | red-700 | the `!` icon + **"Why this alert fired:"** + the badge text "High exposure" |

## 4. Contrast

Measured with the WCAG relative-luminance formula. **Confirm each with a Figma contrast
plugin and screenshot it** — the lab needs the screenshots. Panels and form backgrounds use
`surface/raised` (slate-100), so text on panels is listed separately.

| Pair | Ratio | AA (4.5 text / 3 control) | AAA (7 text) |
|---|---|---|---|
| text/primary on white (ink-900) | 17.79:1 | Pass | Pass |
| text/primary on slate-100 | 16.00:1 | Pass | Pass |
| text/secondary on white (gray-600) | 7.56:1 | Pass | Pass |
| text/secondary on slate-100 | 6.79:1 | Pass | **Fail** |
| white on action/primary (blue-700) | 6.70:1 | Pass | **Fail** |
| white on action/primary-hover (blue-800) | 8.72:1 | Pass | Pass |
| Error text red-700 on white | 6.47:1 | Pass | **Fail** |
| Error text red-700 on slate-100 | 5.82:1 | Pass | **Fail** |
| Success text green-700 on white | 5.02:1 | Pass | **Fail** |
| Success text green-700 on slate-100 | 4.51:1 | Pass (just) | **Fail** |
| Recall text amber-700 on white | 5.02:1 | Pass | **Fail** |
| Recall text amber-700 on slate-100 | 4.51:1 | Pass (just) | **Fail** |
| Control border slate-500 on white | 4.76:1 | Pass (3.0) | — |
| Control border slate-500 on slate-100 | 4.28:1 | Pass (3.0) | — |
| Focus ring blue-700 on white | 6.70:1 | Pass (3.0) | — |
| Focus ring blue-700 on slate-100 | 6.02:1 | Pass (3.0) | — |

Disabled controls are exempt from contrast. Under the change in section 1, Review and send is
no longer disabled.

**AAA gap — proposed to Noah, not applied:** swap these primitives so every text pair is 7:1 or higher.
| Token | Now | Proposed | On white | On slate-100 |
|---|---|---|---|---|
| text/secondary | gray-600 `#4B5563` | gray-700 `#374151` | 10.31 | 9.27 |
| action/primary | blue-700 `#1D4ED8` | blue-800 `#1E40AF` (hover → blue-900 `#1E3A8A`) | 8.72 | 7.84 |
| feedback/error | red-700 `#B91C1C` | red-800 `#991B1B` | 8.31 | 7.47 |
| feedback/success | green-700 `#15803D` | green-800 `#166534` | 7.13 | 6.41 |
| feedback/recall | amber-700 `#B45309` | amber-800 `#92400E` | 7.09 | 6.37 |

Green-800 and amber-800 still fall short on slate-100. To close that gap, give status banners a
white background (`surface/page`) rather than a transparent one.

## 5. Larger text — duplicate `M-03 Compose, typing`

M-03 has the most text and typed content, so it's the hardest case. Duplicate it as
`M-03 Larger text` and double every text style: Heading/L 24 → 48, Heading/M 18 → 36,
Body 16 → 32, Label/Error 14 → 28, Required 12 → 24. Then check:
- No label is clipped, and no label overlaps its field. Labels wrap onto extra lines instead.
- The buttons grow taller and stack vertically if they don't fit side by side.
- The typed reason is fully readable in the textarea. The frame can get taller; the width stays 390.

In the HTML version, the same check is browser zoom to 200% at 390px wide.

## 6. Text alternatives

| Image | Where | Alt text |
|---|---|---|
| Exposure meter (bar graphic) | 01, alert card | "Exposure rising, above the site's agreed limit" |
| Banner icons `!` `i` `✓` | 01, 03, 04, 06, 07 | Decorative: hidden, because the words next to them say the same thing |
| Chinook Power logo | Only if placed on the Cover or screens | "Chinook Power" |

## 7. One fix — the exposure meter on `01 Alert, escalate`

**Problem found:** the exposure meter had its text on a plain `<div>`:
```html
<div class="meter" aria-label="Exposure level elevated"><span></span></div>
```
`aria-label` isn't allowed on an element with no role (ARIA in HTML spec), and NVDA, JAWS
and VoiceOver don't read it there. A screen reader user moving through the alert card heard
the dollar amount and then nothing for the meter. They missed the one cue that exposure was
**rising**, which is the reason to escalate. It also failed WCAG 1.1.1 (non-text content).

**Fix:**
```html
<div class="meter" role="img" aria-label="Exposure rising, above the site's agreed limit"><span></span></div>
```
`role="img"` makes the meter an image in the accessibility tree, so its label is used as the
alt text. The wording also changed from "elevated" to say *direction* and *against what*,
matching what the bar shows.

**Checked (Melody, 2026-10-09, NVDA + Chrome on Windows 11):** opened the before and after
versions of `01-alert-escalate.html`. In each, read the alert card with Down Arrow, then went
to the top of the page and pressed G (next graphic).
- **Before:** the meter was skipped. Down Arrow went straight from "Estimated exposure this
  hour" to "Why this alert fired…", and G said "no next graphic".
- **After:** Down Arrow read "graphic, Exposure rising, above the site's agreed limit" between
  those two lines, and G jumped to the meter and read the same.
- **Result:** fixed. The meter now has a text alternative that screen readers announce
  (WCAG 1.1.1). Nothing else on the page changed; the two pages look the same and read the
  same apart from the meter.

In Figma: place the before and after as two copies of the alert card, each with its note and
the screen reader output.

---

## Requests to teammates (found while checking)

**Nathan (01, 03, 04, 07):**
- Fixed by Melody: stylesheet paths (now `../styles/`), the missing classes (`.stack`,
  `.eyebrow`, `.actions`, `.meter`, `.dialog-card`, now in `components.css`) and the
  footer navigation links. Check the new classes look how you meant them to.
- Still open: each screen loads `scripts/app.js`, which doesn't exist in the repo. Commit
  it if you have it (the path would be `../scripts/app.js`), or remove the script tag.
- `02`: make Review and send enabled (see section 1).
- `04`: use the design system's native `<dialog>` (component 6) rather than
  `role="dialog" aria-modal="false"` on a div. The native one keeps focus inside the dialog and
  closes on Esc, and it's what the Figma component shows.
- `01`: the "High exposure" badge reuses the Required marker (`.required`). It shows a red
  asterisk and is read as "star High exposure". It needs its own status badge.

**Altesse (05, 06, 08):**
- `05`: put "Sending…" in a `role="status"` region so it's announced without moving focus.
- `06`: at the top, add an error summary that takes focus when the page loads
  (the GOV.UK error summary pattern). In it, link "Error: contact email missing…" to the field.
  On the field, connect the message with `aria-describedby` and set `aria-invalid="true"`.
- `07` (shared): the countdown should not announce every second. Keep it out of the live
  region and announce only "10 seconds left to recall" and "Recall window closed".

**Noah:** the AAA colour proposal in section 4.
