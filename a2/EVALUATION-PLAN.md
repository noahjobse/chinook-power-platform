# Assignment 2: Evaluation and Measurement Plan

**Team Merit Order** (DSGN-4000 Project 5): Noah Jobse, Melody Shih, Altesse Imena, Nathan Woyessa
**Weight:** 10% · **Marks:** /100 · **Due:** Oct 22, 2026 11:59 PM

**Prototype under test:** the Merit Order exposure desk for a retail electricity provider. The
primary task is **sending a curtailment notice** to a business customer, the highest-stakes action
on the desk because the message is irreversible once it reaches the customer. The task path is
`01 alert -> 02/03 compose -> 04 confirm -> 05 sending -> 07 sent`, with an error branch to
`06 validation error` (the send is rejected because the site's contact email is missing; everything
the operator typed is kept) and two recovery paths: `06 -> Fix and retry -> 07`
(resend) and `07 -> recall -> 08` (recall a sent notice). The riskiest moments are the failed send
and the wrong-customer send, so the plan centres on them.

Working notes live here; the Brightspace submission is the exported Word or PDF. This plan is written
before any session runs. Nothing below reports a finding, because no measured session has been run.

---

## 1. Questions and decisions
_Owner: Noah._

Three questions about what operators do on the curtailment-notice task. Each names the design decision
its answer settles and the evidence that will answer it.

**Q1. Can an operator recover from a failed notice send without help and without re-typing the notice?**
- _Decision it settles:_ keep the send error inline on the compose screen with the typed values
  preserved (the current `06` design), or move the failure to a separate "Send problem" screen.
- _Evidence:_ observed sessions; the `notice_send_failed` and `notice_resent` events, and whether the
  resend re-typed any values.

**Q2. At the confirm step, does the operator check which business and site they are about to curtail
before committing?**
- _Decision it settles:_ keep the confirm dialog (`04`) as a passive summary that names the business and
  site, or require the operator to re-enter the site number before Confirm send is enabled.
- _Evidence:_ observed sessions; time and hesitation at `04`; `notice_confirmed` versus back-navigation
  to compose.

**Q3. When an operator has sent a notice to the wrong customer, can they find and use Recall before
giving up?**
- _Decision it settles:_ surface Recall as a primary action on the sent screen (`07`), or leave it in a
  secondary menu.
- _Evidence:_ observed sessions; the `notice_recalled` event; whether the one hint was needed.

Each answer leads to a different build. A question whose answers both lead to the same action was
dropped (for example, "do operators like the confirm dialog").

---

## 2. Method, participants and script
_Owner: Noah._

### Methods
- **Observed think-aloud sessions** (two): the operator works the task while saying what they are
  looking for. Shows what people do and where they hesitate; does not show how often it happens.
- **The note-taker's event log** (Section 3): a timed record of defined events, because a Figma
  prototype cannot log anything itself.
- **One neutral follow-up question** after each task: a single expectation question. Shows what the
  operator expected, not whether a problem is common.
- **Inspection** (Section 4): heuristic, keyboard and contrast checks. Shows the specification, not
  behaviour.

### Participants
- **Two sessions**, each with a student from another team. No real desk operators are used; the
  persona cards carry the role.
- **Roles:** the facilitator reads the script and gives the one hint; the note-taker keeps the event
  log; the timekeeper runs the clock. The facilitator for a task must be someone who did **not** build
  the tested screens. Noah built the error and recovery branch (`05/06/08`) and the design system, so
  Noah does not facilitate the send-failure or recall tasks; Nathan facilitates those. Nathan built the
happy-path screens the tasks pass through (`01/04/07`) but not the screens each task evaluates (the
validation error `06` and the recalled `08`), so he is clear of the screens under scrutiny.
- **Fallback:** if no external participant is available, a team member who did not build the tested
  screens acts from a persona card and the session is labelled **"simulated"** in the log.

### Persona cards
Two synthetic cards (Appendix A), each with an invented name, the details the task needs (business,
site, contact email, curtailment window, reason), a reason for acting, and a situation to act out. A third card is held as the
simulated fallback.

### Script, word for word

**Introduction and consent** (read aloud, under 40 seconds; the consent is the Section 4 wording,
word for word):
> "Thanks for helping us. Here is your card. We are testing our curtailment-notice screens, not you.
> Please use only the invented operator and customer on this card. We will write notes about what
> happens on the screen, with no names, keep them in our team's course folder, and delete them at the
> end of term. We only write notes: no audio, no video and no screen recording. You can stop at any
> time and it will not affect anything. Is that OK to start?"

**Task A — send a curtailment notice (card 1, the send fails once).**
> "You are the exposure desk operator on your card. An alert says one customer is over their limit for
> the next two hours. Using only the details on your card, send that customer a curtailment notice.
> Everything you need is on the card."
- Starting frame: `01 alert`. States it should pass: `01 -> 02/03 compose -> 04 confirm -> 05 sending
  -> 06 validation error -> 07 sent`. Target time: about 5 minutes.
- **Success:** the Notice sent screen (`07`) with no hint. **Aided:** the hint was given. **Abandoned:**
  the operator stops, or 6 minutes pass.
- **Hint (once, after 60 seconds stuck):** "Read the message at the top of the form."
- **Follow-up (neutral):** "What did you expect to happen after you pressed Send?" Not: "Was the error
  confusing?"

**Task B — the notice went to the wrong customer (card 2, recall it).**
> "You have just sent a curtailment notice, and you realise it went to the wrong customer. Using the
> screen in front of you, put that right."
- Starting frame: `07 sent`. States it should pass: `07 -> recall -> 08 recalled`. Target time: about
  3 minutes.
- **Success:** the Recalled screen (`08`) with no hint. **Aided:** the hint was given. **Abandoned:**
  the operator stops, or 4 minutes pass.
- **Hint (once, after 60 seconds stuck):** "Look at the actions on the sent screen."
- **Follow-up (neutral):** "What did you look for first?" Not: "Was Recall hard to find?"

**Think-aloud request:** "Please say what you are looking for as you go, or just work and tell us
afterwards."
**Thank-you:** "That is everything. Thank you. Your notes will be anonymous and deleted at the end of
term."

Each session is kept to about ten minutes across both tasks.

---

## 3. Measures and event log
_Owner: Noah._

All measures are defined here before any session runs, each with its instrument and where it is stored.

### Measures
| Measure | Definition | Instrument | Stored |
|---|---|---|---|
| Unaided task success | Task A: Notice sent (`07`) with no hint. Task B: Recalled (`08`) with no hint. | observation sheet, code `success` | team course folder, session codes only |
| Time on task | first click to the success frame, successful attempts only; reported as the median and the number of sessions | timekeeper's clock + sheet | team course folder, session codes only |
| Errors | count of `notice_send_failed` | event log | team course folder, session codes only |
| Recoveries | count of `notice_resent` with no values re-typed; counted separately from errors | event log | team course folder, session codes only |
| Follow-up answer | the one expectation answer per task, paraphrased, no identity | observation sheet | team course folder, session codes only |

**Observation sheet:** three columns, kept by the note-taker: _time_ · _what happened or was said_ ·
_interpretation_.

Measures that cannot change a decision (clicks, page views, "likes") are left out.

### Event log
A Figma prototype records nothing, so the note-taker writes each event with its time. Every event uses
a random session code such as `s-7f3a`. No event ever records a real name, an email address, a real
customer, or anything typed into the prototype.

| Event | Trigger | Details (each serves a question) | Serves | Never contains | Repeats | Missed |
|---|---|---|---|---|---|---|
| `notice_compose_started` | compose screen (`02`) opens from an alert | session code, persona card, alert id | Q2 baseline | typed body, customer identity | one per task start | marked "not seen", not counted |
| `notice_confirmed` | operator presses Send on confirm (`04`) | session code, seconds since compose started | Q2 | typed body | one per confirm | "not seen", not counted |
| `notice_send_failed` | the Validation error frame (`06`) appears | session code, attempt number, persona card | Q1 | typed body, values | one per send attempt | "not seen", not counted |
| `notice_resent` | operator presses Fix and retry on `06` | session code, attempt number, kept values (reason, window) re-typed (yes/no) | Q1 | typed body | one per resend | "not seen", not counted |
| `notice_sent` | the Notice sent frame (`07`) appears | session code, aided (hint given yes/no) | Q1, Q3 | customer identity | one per Task A | marks Task A incomplete |
| `notice_recalled` | operator presses Recall (`07 -> 08`) | session code, seconds since notice sent, aided (yes/no) | Q3 | customer identity | one per Task B | marks Task B incomplete |
| `hint_given` | facilitator gives the one hint after 60 seconds stuck | session code, task, step | all (marks the session aided) | n/a | one per task at most | n/a |

---

## 4. Consent, data and accessibility checks
_Owner: Melody._

The checks are run in Lab 2. Here the team states exactly what it will check and what each
check cannot show.

### Consent (read aloud, under 40 seconds)
About 80 words, roughly 30 seconds read at a normal pace. The introduction in the Section 2 script
reads these exact words.
> "We are testing our curtailment-notice screens, not you. Please use only the invented operator and
> customer on this card. We will write notes about what happens on the screen, with no names, keep them
> in our team's course folder, and delete them at the end of term. We only write notes: no audio, no
> video and no screen recording. You can stop at any time and it will not affect anything. Is that OK to
> start?"

- **Voluntary:** the session starts only on a clear yes. A no, or stopping part-way, is not recorded as a failure; the event log marks the session "stopped" and nothing else.
- **Recording:** this plan records nothing but written notes. If the team ever wanted audio, video or screen recording, it would ask a separate yes-or-no question first, and a no would change nothing.
- **Nothing personal is asked:** no name, email, course or team. Following the brief, the team never asks about health or disability and never acts one out. If a participant mentions either, it is not written down.

### Data plan
| Data | Why needed | Stored / who sees | Submitted as | Deleted |
|---|---|---|---|---|
| Observation sheet (time, what happened or was said, interpretation; includes the follow-up answer) | to answer Q1, Q2, Q3 | team course folder; the four team members and the instructor | counts and short paraphrased quotes with session codes | end of term |
| Event log | to answer Q1, Q2, Q3 | team course folder; team and instructor | counts with session codes | end of term |
| Timing sheet | time-on-task measure | team course folder; team and instructor | median and number of sessions | end of term |
| Inspection notes (heuristic, K1 to K7, contrast screenshots) | to find problems no session shows | team course folder; team and instructor | merged findings with frame and severity | kept with the project files; they contain no participant data |

- Sessions are identified only by a random code such as `s-7f3a`, chosen at the start of the session.
  **No list linking a code to a person is kept**, so the notes cannot be traced back to anyone.
- No names, emails, or anything typed into the prototype are recorded. The persona cards are invented and hold no participant data.
- Only the summary column ("Submitted as") leaves the team folder.

### Heuristic inspection
- **Heuristic set:** Nielsen's ten usability heuristics.
- **Frames:** every frame on the tested path, `01` to `08`, mobile (`M-`) and desktop (`D-`).
- **Inspectors:** all four members (Noah, Melody, Altesse, Nathan). Each works **alone first** and writes one note per problem: frame, heuristic number, what is wrong, and where on the frame.
- **Merging:** the team then meets once. Notes with the same cause in the same place become one finding, which records how many inspectors found it. Severity and confidence follow Section 5.
- **Builder bias:** each member built some of the screens, so each finding also records whether someone who did **not** build that frame found it. A problem found only by its builder is still
  kept.

### Keyboard, names and non-colour cues
The team defined them from the GL1 Accessibility page, each tied to a WCAG 2.2 criterion.

| Check | What is checked on the annotated frame | WCAG 2.2 |
|---|---|---|
| K1 | Every control has a numbered focus marker; nothing is reachable by mouse only | 2.1.1 |
| K2 | The focus order follows the reading order and the task | 2.4.3 |
| K3 | Every control has a visible focus variant (2px `focus/ring`, 2px offset), not covered by anything else | 2.4.7, 2.4.11, 2.4.13 |
| K4 | No keyboard trap; a dialog keeps focus inside it, closes on Esc and returns focus to what opened it | 2.1.2 |
| K5 | Every input has a visible label, and its accessible name contains the visible words | 3.3.2, 2.5.3, 4.1.2 |
| K6 | States are announced: required, read-only, invalid, sending, sent, recalled | 4.1.2, 4.1.3 |
| K7 | Errors are given in words, linked to their field, and listed in an error summary that takes focus | 3.3.1, 3.3.3 |

Checked on the mobile frames using the GL1 focus-order markers, names and states. Desktop frames are
checked for K2 only, because the two-column layout changes the reading order.

| Frame | Checks | Look for |
|---|---|---|
| `02` Compose, empty | K1, K2, K3, K5, K6 | **Review and send** must have a Tab stop (GL1 decision: it stays enabled); read-only Recipient site and Contact email keep their Tab stops |
| `03` Compose, typing | K1, K2, K3, K5, K6 | the success banner gives its meaning with the `✓` icon and words |
| `04` Confirm | K2, K3, K4, K6 | focus moves into the dialog, stays there, and Esc or Cancel returns to compose; the business and site are named in the text |
| `06` Validation error | K1 to K7 | an error summary ("There is a problem") takes focus; its link goes to Contact email; the field is marked invalid; the typed Reason and window are still there |
| `07` Sent | K1, K3, K6 | **Recall notice** is reachable; "Sent" is announced; the countdown does not announce every second |
| `08` Recalled | K2, K6 | "Notice recalled" is announced without moving focus |

**Not colour alone.** For each of the five meanings below, confirm there is an icon or words as well
as colour. Then view each frame with colour removed (a greyscale plugin) and confirm the meaning can
still be read (WCAG 1.4.1).

| Meaning | Frames | Cue that must be there besides colour |
|---|---|---|
| Error | `06` | `!` icon + the word "Error:" + a 2px field border |
| Required | `02`, `03`, `06` | asterisk + the word "Required" |
| Success | `03`, `07` | `✓` icon + "Sent:" or "Required fields complete" |
| Recall window | `04`, `07` | `!` icon + "Recall window open" + "60 seconds remaining" in words |
| Alert severity | `01` | `!` icon + "Why this alert fired:" + the badge text |

**Timing.** The 60-second recall on `07` is a time limit. The heuristic meeting records whether the
limit is essential, which is the WCAG 2.2.1 exception, and notes it against WCAG 2.2.3 No Timing.

Every result is recorded as **"specification checked, not behaviour."**

### Contrast
Every text and control colour pair on the tested path, checked with Figma's **Check color contrast**,
with a screenshot of each result. Each pair has two targets:
- **AA, the brief's target:** 4.5:1 for text and 3:1 for large text (WCAG 1.4.3), and 3:1 for control
  borders and the focus ring (WCAG 1.4.11).
- **AAA, the team's goal:** 7:1 for text (WCAG 1.4.6). A pair below 7:1 is recorded as an AAA gap. The GL1 Accessibility page has the token swap proposed for each gap.

The "Calculated" column is worked out from the design tokens with the WCAG formula as a specification: Figma's check confirms or corrects it.

| # | Pair | Frame | Target | Calculated |
|---|---|---|---|---|
| 1 | Body text ink-900 `#14181F` on panel slate-100 `#F1F3F5` | `02`–`07` | 4.5 / 7 | 16.00:1 |
| 2 | Help text gray-600 `#4B5563` on panel `#F1F3F5` | `02`, `03`, `06` | 4.5 / 7 | 6.79:1 |
| 3 | "Required" marker red-700 `#B91C1C` (12px) on panel `#F1F3F5` | `02`, `03`, `06` | 4.5 / 7 | 5.82:1 |
| 4 | Error summary and field error red-700 `#B91C1C` on panel `#F1F3F5` | `06` | 4.5 / 7 | 5.82:1 |
| 5 | Success banner green-700 `#15803D` on panel `#F1F3F5` | `03`, `07` | 4.5 / 7 | 4.51:1 |
| 6 | Recall banner amber-700 `#B45309` on dialog white `#FFFFFF` | `04` | 4.5 / 7 | 5.02:1 |
| 7 | Recall banner and countdown chip amber-700 `#B45309` on panel `#F1F3F5` | `07` | 4.5 / 7 | 4.51:1 |
| 8 | Primary button label white `#FFFFFF` on blue-700 `#1D4ED8` (Review and send, Confirm send, Fix and retry) | `03`, `04`, `06` | 4.5 / 7 | 6.70:1 |
| 9 | Secondary button label ink-900 `#14181F` on white `#FFFFFF` (Cancel, Back, Recall notice) | `03`, `04`, `06`, `07` | 4.5 / 7 | 17.79:1 |
| 10 | Field border slate-500 `#64748B` on panel `#F1F3F5` | `02`, `03`, `06` | 3 | 4.28:1 |
| 11 | Error field border (2px) red-700 `#B91C1C` on panel `#F1F3F5` | `06` | 3 | 5.82:1 |
| 12 | Focus ring blue-700 `#1D4ED8` on panel `#F1F3F5` | `02`–`07` | 3 | 6.02:1 |

**Own prototype not scannable by browser tools: Figma canvas.**

### Limits of Section 4
- Inspection shows the specification, not what an operator who relies on a keyboard or a screen reader would actually do.
- The Figma prototype is not tested with a screen reader. Two screen-reader checks were made on the
  HTML version with NVDA and Chrome: the GL1 fix to the `01` exposure meter (before and after), and
  a keyboard-only pass of the `06` error state on 22 October 2026 (the error was announced on arrival
  and linked to its field). Both are noted here, are not measured sessions, and say nothing about how
  a participant would get on.
- No participant is recruited because they use a keyboard or assistive technology, and none is asked, so the sessions cannot show how such a user would get on.
- The contrast check covers the colours in the design tokens. It does not cover glare or how a
  particular monitor shows them.

---

## 5. Analysis and decision rules
_Owner: Altesse._

Written before any session runs. A rule changed after results are seen is recorded as a change to the
plan.

- **Severity:** 0 not a problem, 1 cosmetic, 2 minor, 3 major, 4 catastrophic, judged by impact,
  frequency and persistence.
- **Confidence** (rated separately): _high_ when the problem shows in more than one session and is
  backed by another source, or is a WCAG failure anyone can reproduce; _medium_ for one clear
  observation plus a matching source; _low_ for one unclear source.
- **Merging:** the same cause in the same place is one finding; count participants, not mentions.
- **Decision rule and claim limit:**
  > _Rule:_ "We redesign the send-failure step (`06`) before the Lab 2 retest if any participant cannot
  > resend without re-typing the notice, or if any finding is severity 3 or 4 with medium or high
  > confidence. Severity 2 is scheduled; severity 1 is noted."
  > _Claim limit:_ "Two sessions can find problems; they cannot tell us how often they happen."

---

## 6. Pilot
_Owner: Nathan._

Before submission, run one task (Task A) with one participant from another team, using persona card 1.
The pilot tests the plan, not the prototype: is the task scenario clear, does the success definition
work, does timing start at the first click, is each event logged once, is the consent short enough?

Record each change in four columns, _what happened · the problem · the change · what is still untested_,
and attach the pilot log (Appendix B, session codes only) with one line on what the pilot did not test.
If no external participant is available, use a member who did not build the tested screens and say so.
If there was no pilot, the appendix reads **"not piloted."** No pilot is ever invented.

_Template row (fill during the pilot):_
> `s-____` · `mm:ss` · what happened or was said · interpretation
> Change: the problem -> the change made -> what is still untested.

---

## 7. Evidence index, sources and AI assistance
_Owner: Noah (assembles)._ This section is not marked on its own.

### Evidence index
Page numbers are added once the plan is exported to Word or PDF.

| Marking criterion | Where it is |
|---|---|
| Questions and decision rules | Section 1 (questions) and Section 5 (rules), pages __ |
| Method, script and pilot | Section 2 and Section 6, pages __; persona cards in Appendix A; pilot log in Appendix B |
| Measures and event log | Section 3, pages __ |
| Consent, data and accessibility checks | Section 4, pages __ |
| Individual decision records | end of this document, pages __; each member also submits their own record to the Assignment 2 individual folder |

**Figma prototype:** [link to be added before submission]

### Member-led
- Noah led Sections 1, 2 and 3 (questions and decisions, method and script, measures and event log) and
  the persona cards, and assembled this section.
- Melody led Section 4 (consent, data, accessibility checks). She also checked Sections 1 to 3 and
  Appendix A against the real screens and corrected them (the `06` validation error, the persona cards,
  Q2, the consent wording), and ran an NVDA check of the `06` error state.
- Altesse led Section 5 (analysis and decision rules).
- Nathan led Section 6 (the pilot) and the pilot log.

### Sources
- J. Nielsen, "10 Usability Heuristics for User Interface Design," Nielsen Norman Group,
  nngroup.com/articles/ten-usability-heuristics. Accessed 22 October 2026.
- W3C, Web Content Accessibility Guidelines (WCAG) 2.2, w3.org/TR/WCAG22. Accessed 22 October 2026.
  Criteria used: 1.4.3 Contrast (Minimum), and in Section 4: 1.3.1, 1.4.1, 1.4.6, 1.4.11, 2.1.1,
  2.1.2, 2.2.1, 2.2.3, 2.4.3, 2.4.6, 2.4.7, 2.4.11, 2.4.13, 2.5.3, 3.3.1, 3.3.2, 3.3.3, 4.1.2, 4.1.3.
- GC Design System (Government of Canada), design-system.canada.ca: the error summary
  (`gcds-error-summary`) and the button guidance on disabled buttons, carried over from GL1. Accessed
  22 October 2026.
- SAIT DSGN-4000, Assignment 2: Evaluation and Measurement Plan (brief), and Graded Lab 1: Accessible
  Stateful Prototype (brief).
- The team's own GL1 prototype (`prototype/app/`) and GL1 build sheet (Accessibility page).

### AI assistance
Tool: Claude (Anthropic), used through Claude Code.
- **Noah:** Claude drafted this plan from the team's GL1 prototype and the Assignment 2 brief: the
  questions, the script, the measures and the event log, and first drafts of the other sections.
- **Melody:** Claude read the real screens' code and the briefs, and used them to check Section 4 and
  Sections 1 to 3; it drafted the Section 4 text and Melody's decision record, recalculated the
  contrast ratios from the design tokens, and wrote the steps for the NVDA check.
- **How it was checked:** the team reviewed every item, mapped it to the real screens, and owns the
  content. Each event and measure was read against the prototype screens (`01` to `08`), and each
  member confirmed their section matches what the screens do. Melody ran the NVDA check with a screen
  reader and corrected the one result the assistant had recorded wrongly (the error summary title is
  not a heading). The GC Design System guidance was read on its site before it was cited. Invented
  data only.

---

## Appendix A: Persona cards
_Owner: Noah._

**Card 1 — J. Okafor, exposure desk operator.** Afternoon shift; alert A-4821 says the site is over its
agreed limit. Needs to curtail **Northside Logistics Ltd, site S-203**, from **9 Oct 2026, 6:30 PM**,
reason: "Demand exceeded the agreed site limit." Site contact email: `ops@northsidelogistics.example`.
Acts out: the first send is rejected because the contact email is missing, and the operator must add
it and retry without re-typing the reason or the window.

**Card 2 — R. Delacroix, exposure desk operator.** Meant to curtail **Harbour Mills**, reason: demand
over the agreed limit. Acts out: the notice has just gone to **Northside Logistics Ltd** instead (the
business shown on the sent screen), and the operator must recall it.

**Card 3 (simulated fallback) — A. Mensah, exposure desk operator.** A standard send that succeeds,
used only if one external participant is unavailable; the session is then labelled "simulated."

No card contains a real person, a real company, or a real email address.

---

## Appendix B: Pilot log
_Owner: Nathan._

> not piloted

_(Replace with the four-column log once the pilot in Section 6 is run. Session codes only.)_

---

## Individual decision records
_One per member, 150 to 250 words, each about a different decision._

### Noah Jobse (the failed-send recovery)
I owned the decision for what happens when a curtailment-notice send fails. My first version sent the
operator to a separate "Send problem" screen with a Try again button. When I walked the task through, I
saw the operator would land on a screen with none of the values they had entered, so a retry meant
re-selecting the customer and re-typing the MW amount, on the one action the desk cannot afford to get
wrong twice.

I rejected the separate screen and kept the error inline on the compose screen (`06`), with every value
the operator typed preserved, because a curtailment notice is irreversible and a retyped value is a
chance to send the wrong number. The cost is a busier compose screen; I judged that smaller than the
risk of a re-entry error.

To check it, I defined the `notice_resent` event to record whether any value was re-typed on the resend,
so a measured session can show whether the preserved-values design actually removes the re-entry rather
than my assuming it does. In the plan, Q1 is written so that a resend requiring re-typing would count
against this decision, not for it.

### Melody Shih (the AAA contrast target) – 242 words
I owned the contrast check in Section 4. I decided to check every text pair on the tested path against
the AAA target of 7:1 (WCAG 1.4.6), as well as the brief's AA target of 4.5:1.

The evidence came from GL1. When I worked out the contrast of our design tokens, the success text and
the recall text on the grey panel came out at 4.51:1, which passes AA by one hundredth. Those are the
words an operator reads on the sent screen (`07`) to know the notice has gone and that a recall window
is open, the moment this plan cares about most. Under a pass-or-fail AA check they are marked as
passing, and no one looks at them again.

I rejected checking against AA only. It is simpler and every pair passes, but a pass that close says
nothing about an operator with low vision or at a dim desk monitor. Our GL1 Accessibility page already
set AAA as the team's goal. Recording both targets keeps the AA result the brief marks, and lists
anything under 7:1 as a gap with its proposed token swap instead of hiding it.

To check it, I recalculated all twelve pairs in Section 4 from our token file using the WCAG formula,
and they matched the GL1 figures. In Graded Lab 2 each pair is confirmed with Figma's Check color
contrast and screenshotted, and a second member re-reads every ratio against its target column.

### Altesse Imena (seed, write 150 to 250 words)
Decision you owned: the redesign trigger is "any participant cannot resend without re-typing," not a
percentage such as "fewer than 80% succeed." Cover the four parts: the decision, the evidence, the
rejected alternative (a percentage rule) and why two or three sessions cannot estimate a rate, and how
you checked it (apply the rule to the pilot log as a dry run; a second member sorts the same log the
same way). Do not reuse Noah's or Melody's decision.

### Nathan Woyessa (the task scenario)

I decided that the participants should receive a task scenario explaining their goal rather than telling them exactly which buttons to press. In our Merit Order prototype the participants are asked to send a curtailment notice using the information on their persona card. I chose this approach because I wanted to see whether someone could understand the task and navigate the interface independently rather than just following directions.

I rejected giving participants the step by step instructions because it could hide usability problems. If I told someone exactly where to click they might end up completing the task successfully even if the interface itself was confusing. This is especially relevant for our prototype because sending a notice to the wrong customer is a very high stake mistake. The participant needs to be able to identify the correct actions from the scenario and the information provided.

To check this decision I included a pilot in Section 6 to see whether a participant could understand the scenario and know what to do without additional instructions. The pilot would also check when the task wording is clear and whether the success criteria can be applied. If the pilot cannot be conducted before submission then I will record that honestly rather than inventing the results. Further usability sessions can provide more evidence about if the scenario works as intended.
