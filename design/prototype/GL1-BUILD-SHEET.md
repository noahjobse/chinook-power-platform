# GL1 Lab 1 build sheet — Merit Order

Everything needed to assemble the graded Figma file fast. One task, 5 pages, two screen
sizes. The web-app extension is optional bonus and is NOT covered here; the grade is the
Figma file only.

Primary task: **Send a curtailment notice.** Chosen because it is the highest-stakes task in
A1, an irreversible external action (the regrettable action from gate #5): a notice sent to the
wrong business is real harm. Starts when the operator escalates an alert; ends when the notice
is sent and the action record confirms it, or it is recalled within 60 seconds. Role: Desk Operator.

Invented data only. No real people, accounts or screenshots.

---

## Who builds what (minimal overlap)

| Person | Owns | Figma page |
|---|---|---|
| **Noah** | Design system (variables, text styles, components) + Cover page. Build FIRST and share. | 1, 3 |
| **Nathan** | Happy-path screens 01, 02, 03, 04, 07 (mobile + desktop) + responsive behaviour + the Flow diagram | 2, 4 |
| **Altesse** | Error + recovery screens 05, 06, 08 (mobile + desktop) + interactive loading/error states | 4 |
| **Melody** | Accessibility page: focus order, labels/names, non-colour cues, contrast results, larger-text frame, alt text, the one fix. She writes the content; a sighted teammate places it. | 5 |

Tonight: Noah lands the design system; everyone roughs in their screens. Tomorrow in class:
wire the prototype, run the contrast plugin, finish accessibility, rehearse the click-through.
Everyone must know the whole file (instructor picks who demos each part).

---

## Page 1 — Cover

- Team name: **Merit Order**
- Members: Noah Jobse, Melody Shih, Altesse Imena, Nathan Woyessa
- Primary task: send a curtailment notice (start/end/who/why, as above)
- Links: paste the prototype play link + the Figma file link
- What each member led: (fill from the table above)
- Sources: Figma Education; any icon set used (e.g. **Lucide**, MIT licensed) — credit it; WCAG 2.2 AA
- AI assistance: "Claude (Anthropic) was used to produce this build sheet (flow, states, token
  values, component list and accessibility content) from our A1. We reviewed every value, built
  and verified the screens ourselves, and confirmed contrast with a Figma plugin." (edit to match
  what you actually keep)

---

## Page 2 — Flow and States

One diagram. Boxes = states, arrows = triggers (label each with the user action or system action).

```
[01 Alert: Escalate]
      | user: taps "Escalate to curtailment notice"
      v
[02 Compose: empty]  --- user: types reason + window --->  [03 Compose: typing/filled]
                                                                  | user: taps "Review and send"
                                                                  v
                                                         [04 Confirm: names the business]
                                                                  | user: taps "Confirm send"
                                                                  v
                                                         [05 Sending: loading]
                                        system: validation fails  |  system: accepted
                                   +------------------------------+------------------+
                                   v                                                 v
                        [06 Error: field message,                         [07 Sent: success
                         typed values kept]                                + 60s recall banner]
                                   | user: fixes field, re-sends                     | user: taps "Recall"
                                   +----> back to [04 Confirm]                       v
                                                                          [08 Recalled: withdrawn, logged]
```

Required states all present: **empty** (02), **typing** (03), **loading** (05), **error** (06),
**success** (07). Error + recovery = the 06 → fix → 04 → 07 loop. Recovery of a regret = 08.

---

## Page 4 — Prototype screens

Build each as a **mobile frame (390 wide)** and a **desktop frame (1440 wide)**. Name them
`M-01 …` / `D-01 …`. Desktop = two columns (alert context left, form right); mobile = single
column, context collapses above the form (layout adapts, does not just shrink).

| # | Frame name | State | Contents |
|---|---|---|---|
| 01 | Alert, escalate | entry | Alert card (site name, business, exposure $, why it fired). Primary button **Escalate to curtailment notice**. |
| 02 | Compose, empty | empty | Fields: **Recipient site** (locked, shows site id + name), **Business** (read-only), **Contact email** (shown), **Reason for curtailment** (empty, required), **Curtailment window** (date/time). Send button **disabled** until valid. Helper text, no errors yet. |
| 03 | Compose, typing | typing | Reason being typed, inline "Required" satisfied, **Review and send** now enabled. |
| 04 | Confirm | confirm | Modal/dialog: "Send curtailment notice to **[Business]** at **[site]**?" Two-step confirm that NAMES the business. Buttons: **Confirm send**, **Cancel**. |
| 05 | Sending | loading | Send button in **loading** variant (spinner + "Sending…"), form locked, cannot double-send. |
| 06 | Validation error | error | Server rejected. Error banner + field-level message, e.g. **"Error: contact email missing for this site — add it before sending."** Shown as icon + word + colour, never colour alone. **All typed values still there.** Button **Fix and retry**. |
| 07 | Sent | success | Success banner "Notice sent to [Business]". **60-second recall** chip counting down + **Recall** button. |
| 08 | Recalled | recovery | "Notice recalled. Nothing was sent." The send and the recall are both logged. |

Must-haves for the rubric: click-through works on BOTH sizes including 06 and 08; the layout
adapts at each size; typed values persist into 06; the Send button uses an **interactive
component** that switches to its loading variant on click.

---

## Page 3 — Design system

### Primitive variables (raw values)
```
color-white        #FFFFFF
color-ink-900      #14181F   (near-black text)
color-gray-600     #4B5563   (secondary text)
color-slate-100    #F1F3F5   (raised surface)
color-slate-500    #64748B   (control borders)
color-blue-700     #1D4ED8   (primary action)
color-blue-800     #1E40AF   (action hover)
color-red-700      #B91C1C   (error)
color-green-700    #15803D   (success)
color-amber-700    #B45309   (recall / warning)
space-1 4 · space-2 8 · space-3 12 · space-4 16 · space-6 24 · space-8 32
radius-sm 6 · radius-md 10 · radius-full 999
```

### Semantic variables (point to a primitive)
```
text/primary       -> ink-900
text/secondary     -> gray-600
text/on-action     -> white
surface/page       -> white
surface/raised     -> slate-100
border/control     -> slate-500
action/primary     -> blue-700
action/primary-hover -> blue-800
feedback/error     -> red-700
feedback/success   -> green-700
feedback/recall    -> amber-700
focus/ring         -> blue-700
```
~12 semantic variables, two layers. Use semantic ones on screens, never raw hex.

### Text styles
```
Heading/L   24 / 32  bold
Heading/M   18 / 26  semibold
Body        16 / 24  regular
Label       14 / 20  medium
Error       14 / 20  medium, color = feedback/error
```

### Components (~10, auto layout, with state variants)
Variants where relevant: **default · hover · focus · disabled · error**, plus **loading** on buttons.
```
1  Button / Primary     (default, hover, focus, disabled, loading)
2  Button / Secondary   (default, hover, focus, disabled)
3  Text field           (default, focus, disabled, error) + label + helper/error line
4  Textarea (reason)    (default, focus, disabled, error)
5  Status banner        (info, success, error, recall) — icon + word, not colour alone
6  Confirm dialog
7  Alert card
8  Required label        ("Required" word + asterisk, not colour)
9  Recall countdown chip
10 Icon button          (+ accessible-name note; e.g. "×" = "Close dialog")
```
Use these on every screen. Do not detach. Focus variant = 2px `focus/ring` outline, 2px offset.

---

## Page 5 — Accessibility

Each subsection below is one block on the Figma canvas. Everything here was checked against
the HTML in `prototype/app/` on 2026-10-09.

Target: the lab marks **WCAG 2.2 AA**. The team's own goal is **AAA**, so both are shown, and
any AAA gap is listed as a gap, not hidden.

### 1. Focus order — on `M-02 Compose, empty`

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
  pressed too early, the field errors appear instead. This follows the GC Design System
  (Canada) button guidance: use a disabled button sparingly and, where possible, block an
  incomplete form with an error message instead. **This needs a change to `02` (Nathan).**
- The read-only fields keep their Tab stops. That way the operator hears which business and
  site they're about to notify before typing anything, which matters for the wrong-recipient risk.
- There is no Back button on `02`, so it's not numbered. If Nathan adds one, it becomes #1
  and everything else moves down one.
- If a read-only **Business** field is added to `02` (it's on `03`), it goes between 1 and 2.
- In Chrome and Edge, the browser's date-time field has one Tab stop for each part (day,
  month, year, hour, minute). In Figma it's still one marker (#4).

### 2. Labels and names

- Every input has a visible label tied to it with `<label for>`: Recipient site, Business,
  Contact email, Reason for curtailment, Curtailment window.
- Help text is linked to its field (`aria-describedby`), so it's read straight after the label.
- **Icon-only buttons: none.** Every button on every screen has visible text (Escalate to
  curtailment notice, Review and send, Cancel, Confirm send, Recall notice, Fix and retry).
  If an icon-only button is added in Figma, it needs a name note:
  `×` = "Close dialog" · info icon = "Why this alert fired" · recall icon = "Recall notice".
- The icons inside banners (`!`, `i`, `✓`) are decorative. Each sits next to words that carry
  the meaning, so they're hidden from screen readers (`aria-hidden="true"`).

### 3. Not colour alone

| Meaning | Colour | Plus |
|---|---|---|
| Required field | red-700 | an asterisk + the word **"Required"** in the label |
| Error | red-700 | the `!` icon + the word **"Error:"** + a 2px border (not just a colour change) |
| Success | green-700 | the `✓` icon + the word **"Sent:"** |
| Recall window | amber-700 | the `!` icon + **"Recall window open"** + a countdown in words ("60 seconds remaining") |
| Alert severity (01) | red-700 | the `!` icon + **"Why this alert fired:"** + the badge text "High exposure" |

### 4. Contrast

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

### 5. Larger text — duplicate `M-03 Compose, typing`

M-03 has the most text and typed content, so it's the hardest case. Duplicate it as
`M-03 Larger text` and double every text style: Heading/L 24 → 48, Heading/M 18 → 36,
Body 16 → 32, Label/Error 14 → 28, Required 12 → 24. Then check:
- No label is clipped, and no label overlaps its field. Labels wrap onto extra lines instead.
- The buttons grow taller and stack vertically if they don't fit side by side.
- The typed reason is fully readable in the textarea. The frame can get taller; the width stays 390.

In the HTML version, the same check is browser zoom to 200% at 390px wide.

### 6. Text alternatives

| Image | Where | Alt text |
|---|---|---|
| Exposure meter (bar graphic) | 01, alert card | "Exposure rising, above the site's agreed limit" |
| Banner icons `!` `i` `✓` | 01, 03, 04, 06, 07 | Decorative: hidden, because the words next to them say the same thing |
| Chinook Power logo | Only if placed on the Cover or screens | "Chinook Power" |

### 7. One fix — the exposure meter on `01 Alert, escalate`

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


### 8. Error state check — `06 Validation error`

**Checked (Melody, 2026-10-22, NVDA + Chrome on Windows 11):** opened `06-error.html` and went
through the error with the keyboard only.
- **On arrival:** NVDA read the error summary, so the error was heard without having to look for it.
- **Headings (H):** H went "Send curtailment notice", "Alert A-4821", "Notice details" and skipped
  "There is a problem", because it is bold text, not a heading. A user moving by heading does not land
  on the error. The GC Design System (Canada) error summary, `gcds-error-summary`, renders its title
  as an `<h2>` inside a `role="alert"` container that takes focus on submit (request below).
- **Summary:** read "There is a problem", a list with one item, and the link "Error: contact email
  missing for this site".
- **Link:** Enter moved focus to Contact email, which was read with its "Required" label, "invalid
  entry", and the error message after the label.
- **Typed values kept:** Tab read the reason text and the curtailment window as entered.
- **Tab order:** error link, Recipient site, Business, Contact email, Reason, window parts, Fix and
  retry, Back, then the footer links.
- **Result:** the error is given in words, linked to its field and announced, not shown by colour
  alone (WCAG 1.4.1, 3.3.1, 4.1.2). One problem found: the summary title is not a heading
  (WCAG 1.3.1, 2.4.6). Known gap: in the static frame, Fix and retry goes to `07` even
  with the email still empty, because there is no validation.

### Requests to teammates (found while checking)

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
  (the GC Design System error summary, `gcds-error-summary`). In it, link "Error: contact email missing…" to the field.
  On the field, connect the message with `aria-describedby` and set `aria-invalid="true"`.
  (Done in the HTML. Still open, from the 2026-10-22 NVDA check: make "There is a problem" an
  `<h2>` so H reaches it, as the GC Design System error summary does.)
- `07` (shared): the countdown should not announce every second. Keep it out of the live
  region and announce only "10 seconds left to recall" and "Recall window closed".

**Noah:** the AAA colour proposal in section 4.
