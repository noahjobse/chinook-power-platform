# Assignment 3 — Feature and Vertical-Slice Specification

> **SUPERSEDED — NOT the submitted A3.** The team submitted the feature built on **F-06** (empty
> required fields reading as pre-filled, the open severity-3 finding), authored by Altesse Imena as a
> Figma build + Word spec. This F-09 recall-countdown document was an earlier direction and was **not
> submitted**. It is kept only for history. The real submission lives in Altesse's `.fig` + Word spec.

**Team Merit Order (DSGN-4000 Project 5)** · Noah Jobse, Melody Shih, Altesse Imena, Nathan Woyessa
**Feature (this draft, superseded):** Recall-window countdown on the Sent screen (from GL2 finding **F-09**)

> Ownership (hybrid split): **Noah** — §1, §2, §5, §8, §9, §10, §11, §12. **Nathan** — §4, runs the §9/§10 retest. **Melody** — §6. **Altesse** — §3, §7. Each member writes their own Individual Decision Record. Noah backfills anything not delivered.
> Sections marked **[OWNER — TO DRAFT]** are stubs with a brief; the owner fills them.

---

## 1. Finding and boundary

**The finding (carried exactly from the GL2 Evaluation Record, Section 4, not re-scored):**

| Field | Value |
|---|---|
| ID | **F-09** |
| Screen | **07 Sent** — the recall window |
| Severity | **2** (minor) |
| Confidence | **Medium** — two reviewers in session s-9c2a |
| Checks behind it | Partner-team walkthrough (session s-9c2a, two reviewers) + WCAG 2.2.1 Timing Adjustable |
| Reviewer evidence | "The 60-second timer isn't as clear as I'd like." "Bump it to a couple of minutes — 60 seconds is quick on a bad network." "A clear digital countdown, like a checkout timer." |

**Priority — why this finding is next.**
By our A2 decision rule we fixed **F-06** this cycle (severity 3, high confidence: empty required fields read as pre-filled on the irreversible send) together with **F-07** (banner tints). That clears every severity-3/4 finding on the path. Among the remaining **open, scheduled** findings — F-05, F-08, F-09, all severity 2 — F-09 is next because it is the only one that (a) sits on a **time-limited** control, so a misread directly costs the operator the one window to undo a wrong notice, and (b) has a **reproducible WCAG basis** (2.2.1 Timing Adjustable), giving two independent reasons to act rather than one.

**Rejected alternative:** F-08 (the confirm/recall caution colour and icon). Rejected because it is colour-and-wording polish already partly addressed by the F-07 banner-tint fix, and a misread there is a moment of confusion, not a lost chance to recall. Lower task consequence, so it is not the feature this cycle.

**Goal.**
- **Start:** the operator has just sent a curtailment notice and is on **07 Sent**.
- **End:** the operator either recalls the notice within the window, or the window closes with the outcome stated plainly.
- **Job story:** *When I have just sent a curtailment notice and realise it may be wrong, I want to see exactly how long I have left to recall it and act before it is too late, so I can undo a wrong notice without guessing.*

**Boundary.**
- **In scope:** the recall affordance on 07 Sent — the always-visible mm:ss countdown, its states (open, expiring, recalling, recalled, failed, window-closed), its indicator, way out, and guard, at 390 and 1440 px.
- **Out of scope:**
  1. The compose/confirm/send path (screens 02–06) — untouched except as a protected path (§5).
  2. The real recall backend and notice delivery — the slice simulates the recall result; it does not integrate a messaging API.
  3. Making the window length configurable per user or per site — it is fixed at **90 seconds** for this slice (the product decision is recorded in Noah's decision record).

---

## 2. Mode and every state

**Mode line.**
- **Mode:** *Recall window open* — a time-limited undo that is active only from the moment the notice is sent until the countdown reaches zero.
- **Indicator (always visible):** the digital countdown chip, "**1:30 · left to recall**", counting down in mm:ss, next to the **Recall notice** button, with the banner "**Recall window open**".
- **Ways out:** **Recall notice** button commits the recall (the deliberate exit); letting the countdown reach zero closes the window (the passive exit). There is no destructive typed input to cancel, so Escape is not bound to a field edit here.
- **Guard:** only when leaving would lose the ability to recall — while the window is open, navigating away warns the operator (built as a `beforeunload` guard; see §8 Departures for the Figma limitation).
- **Focus on entry:** on landing on 07 Sent, focus rests on the **Recall notice** button so the one time-sensitive action is immediately reachable. **On exit:** focus moves to the resulting status region (recalled success, recall-failed alert, or the "window closed" message).

**State table.** Every state, including empty/closed, in progress, failed and removed. Exact on-screen words are quoted.

| State | Trigger | What the user sees (exact words) | Data kept | Focus next |
|---|---|---|---|---|
| **Open** (active) | Notice sent; land on 07 Sent; >20 s left | Banner "**Recall window open** / Recall this notice before the countdown reaches zero." · chip "**1:30 · left to recall**" counting down · button "**Recall notice**" | Notice id (CO-2026-1048), seconds remaining | Recall notice button |
| **Expiring** | Countdown reaches 20 s | Chip turns amber, label changes to "**left — hurry**", countdown continues (e.g. "0:18"); live region announces "**20 seconds left to recall.**" | Same | Stays on Recall notice button |
| **Recalling** (in progress) | Operator presses **Recall notice** | Button busy: label "**Recalling**" with spinner, disabled; live region "**Recalling the notice.**" | Notice id | Stays on the busy button |
| **Recalled** (success / removed) | Recall completes | Screen 08: banner "**Notice recalled** / Nothing was sent to the business." (green, `role="status"`); action record shows "**Notice recalled**" | Record that the notice was recalled; both send and recall logged | Success banner |
| **Failed** | Recall could not complete (window closed at the edge / request failed) | Screen 07f: banner "**Recall failed** / The recall window closed before the recall could complete. The notice was not recalled and remains sent to the business." (red, `role="alert"`) + guidance to raise with a supervisor | Notice id; the attempt is logged | Error alert |
| **Window closed** (empty / expired) | Countdown reaches 0:00 with no recall | Chip "**0:00 · window closed**"; banner "**Recall window closed** / This notice can no longer be recalled."; button disabled, label "**Recall window closed**"; live region announces the same | Notice id (final, sent) | Next action / done |

---

## 3. Data — [ALTESSE — TO DRAFT]

**Brief (self-contained):** List the synthetic test values and the state each produces, and state the rules. Use these exact placeholders already in the slice: Business **Northside Logistics Ltd**, Site **S-203**, Alert **A-4821**, Record **CO-2026-1048**, window **90 s**. Cover the five required value kinds against the countdown input (the window length / `?t=` seconds) and the notice fields shown on 07 Sent:

- **Valid:** `t = 90` → Open state, chip shows 1:30.
- **Exactly at a limit:** `t = 20` → enters Expiring immediately; `t = 1` → one tick then Window-closed.
- **Invalid:** `t = abc` or negative → falls back to the 90 s default (state the rule).
- **Very long:** a very long business name → must truncate/wrap in the action record without breaking the chip layout at 390 px.
- **Empty:** `t` absent → default 90 s (Open).

State the **rules**: types and limits (window is a positive integer number of seconds, default 90); what is displayed (mm:ss); what is **stored** (notice id, recall outcome, both logged in the action record) and what is **never stored or shown** (no customer personal data beyond the invented operator/business; no audio/video). Reuse the same values in the Figma frames.

---

## 4. Acceptance criteria — [NATHAN — TO DRAFT]

**Brief:** Number each criterion; write each in four parts — **given / when / then (an observable response) / what stays unverified**. "Works correctly" is not a criterion: two people must reach the same pass or fail. Cover: the normal recall path, the expiring warning, the failed path, the window-closing (way out/guard), and focus. Figma cannot run focus or live-region announcements, so label those "specification checked, not behaviour." Starter set to expand (at least 8–10 criteria):

- **AC1 — Open indicator.** *Given* a notice was just sent, *when* 07 Sent loads, *then* a banner reads "Recall window open" and a chip shows a mm:ss time counting down from 1:30. *Unverified in Figma:* the per-second tick (behaviour).
- **AC2 — Expiring warning.** *Given* the window is open, *when* 20 seconds remain, *then* the chip turns amber and the label reads "left — hurry". *Unverified:* the announcement (behaviour).
- **AC3 — Recall success.** *Given* the window is open, *when* the operator presses "Recall notice", *then* the screen shows "Notice recalled / Nothing was sent to the business." *Unverified:* the spinner/busy transition timing.
- **AC4 — Window closed.** *Given* the window is open, *when* the countdown reaches 0:00 with no recall, *then* the chip reads "0:00 · window closed", the button is disabled and labelled "Recall window closed", and the banner reads "Recall window closed / This notice can no longer be recalled."
- **AC5 — Failed path.** *Given* a recall that cannot complete, *when* it fails, *then* an alert reads "Recall failed … remains sent to the business."
- **AC6+ — Focus/guard** (spec-checked, not behaviour in Figma): focus on entry is the Recall button; leaving while open warns the operator.

---

## 5. Protected paths and baselines

**Protected path:** the send-success path that the feature sits on — **02/03 Compose → 04 Confirm → 05 Sending → 07 Sent**. The recall feature is added *beside* the existing "Sent" success confirmation; it must not change the send result itself.

**Regression checks (run exactly as first done):**
- **RC1 — Send still succeeds.** On 390 px, send a valid notice; 07 Sent still shows the success banner "Sent: Curtailment notice sent to Northside Logistics Ltd." with the action record intact, exactly as before the feature.
- **RC2 — Error recovery unchanged.** The 06 Error path still lets the operator resend without re-typing the notice (the F-06/F-07 fixes from GL2 stay intact).

**Baselines.** Before building, copy each frame the feature changes or sits next to into the Baseline section at a fixed size, lock it, name it `BL-` + frame id, and list its intended differences. Later compare built screens against these in Difference blend mode; any unlisted difference is a defect.

| Baseline | From frame | Intended differences |
|---|---|---|
| **BL-07** | 07 Sent (pre-feature) | Adds the "Recall window open" banner, the countdown chip, and the Recall notice button |
| **BL-04** | 04 Confirm | None intended — must stay pixel-identical (protected) |
| **BL-06** | 06 Error | None intended — must stay pixel-identical (protected) |

---

## 6. Annotate every control + contrast — [MELODY — TO DRAFT]

**Brief (feeds directly from your A2 accessibility work):** Beside every control on the recall path, at **both** sizes (390 and 1440), add a numbered note card with: element or role, name, keys, state, focus next. Controls on the path: the **Recall notice button**, the **countdown chip** (status, not a control), the **"Recall window open" banner** (`role="group"`, label "Recall window"), and the **live region** (`role="status"`, `aria-live="polite"`). Name the status/alert region for each message, and never show a state by colour alone (the expiring state also changes the label to "left — hurry", not only the amber tint). Add the note "**Specified in Figma, not tested in a browser**".

Then list Figma's **Check color contrast** result for each new text/background pair — reuse the GL2 contrast rows that already apply (C-05 success green, **C-06/C-07 recall amber**), and add any new pair the countdown/expiring chip introduces:

| Row | Frame | Pair | Ratio | Target | Decision |
|---|---|---|---|---|---|
| C-07 | 07 Sent | Recall amber-700 #B45309 on panel #F1F3F5 | 4.51:1 | 4.5:1 body | pass AA (confirm with screenshot) |
| C-new | 07 Sent (expiring) | *[fill: expiring chip text on amber tint]* | *[fill]* | 4.5:1 / 3:1 | *[fill]* |

---

## 7. Web and mobile differences — [ALTESSE — TO DRAFT]

**Brief (self-contained table):** States, words and limits stay the same on both; only the interaction differs. Fill Aspect / Web / Mobile / Consequence:

| Aspect | Web (1440) | Mobile (390) | Consequence |
|---|---|---|---|
| Pointer / keyboard / touch | Recall via click or Enter/Space on the focused button | Recall via tap | *[fill]* |
| System pickers | n/a | n/a | — |
| Long text (business name) | wraps in the wide action record | *[fill: wrap/truncate]* | layout must not push the chip off-screen |
| Sticky bars | *[fill]* | a sticky footer must not cover the focused Recall button | focus could be hidden |
| Target size (WCAG 2.5.8) | Recall button ≥ 24×24 px | Recall button ≥ 24×24 px, comfortable tap target | *[fill]* |

---

## 8. Implement the changes

**The slice (built).** The recall feature is built into the Prototype page so the whole primary task runs from the first screen (01 Alert) to the last (07 Sent / 08 Recalled) with the feature in place, at 390 and 1440 px. Every state in §2 is a wired screen:
- `07-sent.html` — Open, Expiring, Recalling, and Window-closed states (one screen, driven by the countdown; `?t=N` shortens the window for testing).
- `08-recalled.html` — Recalled success.
- `07-recall-failed.html` — Failed.

The mode keeps its indicator (the mm:ss chip), its way out (the Recall notice button / letting it close), and its guard (the leave-while-open warning).

**Built properly.** The recall chip is a reusable `.recall-countdown` component in `components.css` with `.is-expiring` and `.is-expired` modifiers; banners reuse the existing `.banner--success / --error / --recall` components and the colour/spacing tokens. **On the Figma port:** use component *instances* and *variables* — no detached copies, no typed colour values.

**Departures (built differently from §2–§7, to reconcile):**
1. **Failed state trigger.** `07-recall-failed.html` exists as a wired screen but is not yet triggered from `07-sent.html` (pressing Recall always resolves to success in the slice). Intended trigger: a recall pressed as the window closes, or a simulated request failure. *Flag as a defect candidate for §10, or add the trigger.*
2. **Guard.** The leave-warning is a browser `beforeunload` dialog, which **Figma cannot run** — label it "specification checked, not behaviour".
3. **Announcements.** The live region announces milestones only (open, 20 s left, recalling, closed), never every second — a deliberate choice (Melody's decision record), not a departure, but noted so §9 labels it correctly.

**Across the application.** Screens/flows that share the changed pattern:
- **Status-banner pattern** (`.banner--*`) is also on 03, 04, 06. The recall work only *reuses* it; no change needed there, but if the banner tint tokens change, retest 03/04/06.
- **The recall/undo pattern itself** is unique to 07 today. If a future "recall" is added to any other irreversible action, it should reuse this component and state table. Order: build 07 first (done), then any new recall surface inherits it. Retest: RC1/RC2 plus the new surface's own send path.

---

## 9. Test the build — [NOAH writes · NATHAN runs the retest]

**Stub.** After the Figma build, on a **named version**, run every acceptance criterion (§4) and every regression check (§5) exactly as written. Record each run: check, version, screen + size, date, who ran it, result (pass / fail / not run + reason), evidence. Label Figma-uncheckable results (focus, announcements, per-second tick) "**specification checked, not behaviour**". Keep every failed run. Nathan (did not build) runs the retest.

| Check | Version | Screen / size | Date | Who | Result | Evidence |
|---|---|---|---|---|---|---|
| *[fill after build]* | | | | | | |

---

## 10. Fix and retest — [NOAH fixes · NATHAN retests]

**Stub.** Fix the one defect that matters most for the task with a single change (leading candidate: wire the **Failed** trigger from Departure #1, so the failed path is reachable). A member who did not make the fix (Nathan) retests it the same way it was found; run one check next to the change too. Put before/after side by side on the Feature page. Give every other defect a decision: fixed / deferred (reason) / not a defect (reason).

## 11. Record the history and the maintenance — [NOAH]

**Stub.** Save named Figma versions **before the build**, **after the build**, **after the fix**, each titled with what changed + why, the finding id (F-09) and the check (≤25 chars title, <140 desc).

## 12. Evidence index, sources and AI assistance — [NOAH]

**Stub.** Map each marking criterion to its section/frame. List what each member led (per the ownership split above), sources (GL2 Evaluation Record; WCAG 2.2 incl. 2.2.1, 2.5.8, 1.4.3; our A2 plan + GL1 prototype), and AI assistance (tool, purpose, how checked) or "No AI assistance".

---

## Submission checklist (team folder, by Nov 6 12:00 PM)
- [ ] Figma link (view access)
- [ ] PDF of the Feature page
- [ ] This Specification as **Word** (.docx)
- [ ] Repository link (merit-order-dsgn)
- [ ] Each member submits their own Decision Record (Word/PDF) to the individual folder
