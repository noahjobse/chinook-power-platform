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

## Page 5 — Accessibility (Melody writes, teammate places)

Show each item on your OWN screens.

**Focus order** — number the controls on `M-02 Compose` in tab order, each with the visible focus variant:
```
1 Back   2 Reason field   3 Curtailment window   4 Review and send   5 Cancel
```

**Labels and names** — every input has a visible label. Icon-only button accessible names:
`×` = "Close dialog" · info icon = "Why this alert fired" · recall icon = "Recall notice".

**Not colour alone** — error = red + "!" icon + the word "Error:"; success = green + check icon +
"Sent"; required = the word "Required" + asterisk. Never colour by itself.

**Contrast** (target ratios, confirm each with a Figma contrast plugin and screenshot it):
```
text/primary on surface/page    ink-900 on white     ~16:1   (need 4.5)
text/secondary on surface/page  gray-600 on white    ~7.0:1  (need 4.5)
text/on-action on action/primary white on blue-700   ~6.3:1  (need 4.5)
Error text on white             red-700 on white      ~5.9:1  (need 4.5)
Success text on white           green-700 on white    ~4.9:1  (need 4.5)
Recall text on white            amber-700 on white    ~5.0:1  (need 4.5)
Control border on white         slate-500 on white    ~4.5:1  (need 3.0, control)
Focus ring on white             blue-700 on white     ~6.3:1  (need 3.0, control)
```

**Larger text** — duplicate one mobile frame, double every text size (16 -> 32, 14 -> 28, 24 -> 48),
show nothing is cut off or overlapping.

**Text alternatives** — alt text for meaningful images: Chinook Power logo = "Chinook Power logo";
exposure sparkline = "Site exposure rising over the last 6 hours". Decorative icons = hidden image.

**One fix (before / after)** — a real before/after you checked:
- Before: the validation error on `06` is shown only by a red border on the field (colour alone).
- After: added an icon + the words "Error: contact email missing" above the field and linked it to
  the input, so it does not rely on colour and a screen reader announces it.
- Checked: non-colour rule satisfied, and error text contrast = red-700 on white ~5.9:1 (plugin).
