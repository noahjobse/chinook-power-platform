# Assignment 2: Evaluation and Measurement Plan

**Team Merit Order** (DSGN-4000 Project 5): Noah Jobse, Melody Shih, Altesse Imena, Nathan Woyessa
**Weight:** 10% · **Marks:** /100 · **Due:** Oct 22, 2026 11:59 PM

**Prototype under test:** the Merit Order exposure desk for a retail electricity provider. The
primary task is **sending a curtailment notice** to a business customer, the highest-stakes action
on the desk because the message is irreversible once it reaches the customer. The task path is
`01 alert -> 02/03 compose -> 04 confirm -> 05 sending -> 07 sent`, with an error branch to
`06 send failed` (which keeps everything the operator typed) and two recovery paths: `06 -> fix -> 07`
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

**Q2. At the confirm step, does the operator check which customer and how many MW they are about to
curtail before committing?**
- _Decision it settles:_ keep the confirm dialog (`04`) as a passive summary, or require the operator
  to re-select the customer or re-enter the MW amount before Send is enabled.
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
send-failed `06` and the recalled `08`), so he is clear of the screens under scrutiny.
- **Fallback:** if no external participant is available, a team member who did not build the tested
  screens acts from a persona card and the session is labelled **"simulated"** in the log.

### Persona cards
Two synthetic cards (Appendix A), each with an invented name, the details the task needs (customer,
MW, duration, reason), a reason for acting, and a situation to act out. A third card is held as the
simulated fallback.

### Script, word for word

**Introduction and consent** (read aloud, under 40 seconds; full consent wording in Section 4):
> "Thanks for helping us. We are testing our curtailment-notice screens, not you. In a moment I will
> give you a card with an invented operator and an invented customer. Please use only the details on
> the card. I will write notes about what happens on the screen, with no names, and we delete them at
> the end of term. You can stop at any time and it will not affect anything. As you work, please say
> what you are looking for, or just work and tell us afterwards. Is that OK to start?"

**Task A — send a curtailment notice (card 1, the send fails once).**
> "You are the exposure desk operator on your card. An alert says one customer is over their limit for
> the next two hours. Using only the details on your card, send that customer a curtailment notice.
> Everything you need is on the card."
- Starting frame: `01 alert`. States it should pass: `01 -> 02/03 compose -> 04 confirm -> 05 sending
  -> 06 send failed -> 07 sent`. Target time: about 5 minutes.
- **Success:** the Notice sent screen (`07`) with no hint. **Aided:** the hint was given. **Abandoned:**
  the operator stops, or 6 minutes pass.
- **Hint (once, after 60 seconds stuck):** "Read the message on the send-failed screen."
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
customer, the MW value tied to a real customer, or anything typed into the prototype.

| Event | Trigger | Details (each serves a question) | Serves | Never contains | Repeats | Missed |
|---|---|---|---|---|---|---|
| `notice_compose_started` | compose screen (`02`) opens from an alert | session code, persona card, alert id | Q2 baseline | typed body, customer identity | one per task start | marked "not seen", not counted |
| `notice_confirmed` | operator presses Send on confirm (`04`) | session code, seconds since compose started | Q2 | typed body | one per confirm | "not seen", not counted |
| `notice_send_failed` | the Send failed frame (`06`) appears | session code, attempt number, persona card | Q1 | typed body, values | one per send attempt | "not seen", not counted |
| `notice_resent` | a resend after a failure, from the preserved compose | session code, attempt number, values re-typed (yes/no) | Q1 | typed body | one per resend | "not seen", not counted |
| `notice_sent` | the Notice sent frame (`07`) appears | session code, aided (hint given yes/no) | Q1, Q3 | customer identity | one per Task A | marks Task A incomplete |
| `notice_recalled` | operator presses Recall (`07 -> 08`) | session code, seconds since notice sent, aided (yes/no) | Q3 | customer identity | one per Task B | marks Task B incomplete |
| `hint_given` | facilitator gives the one hint after 60 seconds stuck | session code, task, step | all (marks the session aided) | n/a | one per task at most | n/a |

---

## 4. Consent, data and accessibility checks
_Owner: Melody._

The checks are run in Graded Lab 2. Here the team states exactly what it will check and what each
check cannot show.

### Consent (read aloud, under 40 seconds)
> "We are testing our curtailment-notice screens, not you. Please use only the invented operator and
> customer on this card. We will write notes about what happens on the screen, with no names, keep them
> in our team's course folder, and delete them at the end of term. Written notes only; we are not
> recording audio, video or your screen. You can stop at any time and it will not affect anything. Is
> that OK?"

### Data plan
| Data | Why needed | Stored / who sees | Submitted as | Deleted |
|---|---|---|---|---|
| Observation notes | to answer Q1, Q2, Q3 | team course folder; team and instructor | counts and short paraphrased quotes with session codes | end of term |
| Event log | to answer Q1, Q2, Q3 | team course folder; team and instructor | counts with session codes | end of term |
| Timing sheet | time-on-task measure | team course folder; team and instructor | median and number of sessions | end of term |

No names, emails, or anything typed into the prototype are recorded; sessions are identified by a
random code such as `s-7f3a`.

### Heuristic inspection
Nielsen's ten heuristics. Each inspector works alone first (Melody and one other member), then notes
with the same cause in the same place are merged into one finding.

### Keyboard, names and non-colour cues
Checked against K1 to K7 using the focus order, names and states annotated on the GL1 Accessibility
page, on the compose step (`02/03`), the confirm dialog (`04`), and the send-failed state (`06`). The
team confirms the send-failed error uses an **icon plus words plus colour**, not colour alone.
Results are recorded as **"specification checked, not behaviour."** Limit: the Figma prototype is not
tested with a live screen reader here; the GL1 before/after fix was verified on NVDA, and that is noted,
not re-run as a measured session.

### Contrast
Each text-and-background pair on the tested path, with its frame and target (4.5:1 body text, 3:1 large
text; WCAG 1.4.3), checked with Figma's **Check color contrast**. Pairs include, for example, the
send-failed error text against its panel on `06`, and the primary Send button label against its fill on
`04`. Add the line: **"own prototype not scannable by browser tools, Figma canvas."**

_Limit of all of Section 4:_ inspection shows the specification, not what a real operator relying on a
keyboard or screen reader would do.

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
| Marking criterion | Where it is |
|---|---|
| Questions and decision rules | Section 1 (questions) and Section 5 (rules) |
| Method, script and pilot | Section 2 and Section 6; persona cards in Appendix A; pilot log in Appendix B |
| Measures and event log | Section 3 |
| Consent, data and accessibility checks | Section 4 |
| Individual decision records | end of this document, one per member |

### Member-led
- Noah led Sections 1, 2 and 3 (questions and decisions, method and script, measures and event log) and
  the persona cards.
- Melody led Section 4 (consent, data, accessibility checks).
- Altesse led Section 5 (analysis and decision rules).
- Nathan led Section 6 (the pilot) and the pilot log.

### Sources
- J. Nielsen, "10 Usability Heuristics for User Interface Design," Nielsen Norman Group.
- WCAG 2.2, success criterion 1.4.3 Contrast (Minimum).
- GOV.UK Design System (error-summary and disabled-button guidance), carried over from GL1.

### AI assistance
Claude (Anthropic) drafted this plan from the team's GL1 prototype and the Assignment 2 brief: the
questions, the script, the measures and the event log, and first drafts of the other sections. The team
reviewed every item, mapped it to the real screens, and owns the content. How it was checked: each
event and measure was read against the actual prototype screens (`01` to `08`); each member confirmed
their section matches what the screens do. Invented data only.

---

## Appendix A: Persona cards
_Owner: Noah._

**Card 1 — J. Okafor, exposure desk operator.** Afternoon shift, pool price over the limit for the next
two hours. Needs to curtail **Westvale Foods by 4 MW for 2 hours**, reason: price breach. Acts out: the
first send fails, and the operator must resend from the send-failed screen without re-typing.

**Card 2 — R. Delacroix, exposure desk operator.** Needs to curtail **Harbour Mills by 6 MW for 1 hour**,
reason: price breach. Acts out: a notice has just been sent to the wrong customer, and the operator must
recall it.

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

### Melody Shih (seed, write 150 to 250 words)
Decision you owned: the send-failed error uses an icon plus words plus colour, not colour alone,
verified on NVDA in GL1. Cover the four parts: the decision, the evidence, the alternative you rejected
(colour-only error state) and why, and how you checked it (the NVDA pass, and the K1 to K7 plan in
Section 4). Do not reuse Noah's decision.

### Altesse Imena (seed, write 150 to 250 words)
Decision you owned: the redesign trigger is "any participant cannot resend without re-typing," not a
percentage such as "fewer than 80% succeed." Cover the four parts: the decision, the evidence, the
rejected alternative (a percentage rule) and why two or three sessions cannot estimate a rate, and how
you checked it (apply the rule to the pilot log as a dry run; a second member sorts the same log the
same way). Do not reuse Noah's or Melody's decision.

### Nathan Woyessa (seed, write 150 to 250 words)
Decision you owned: the tasks are given as scenarios with a reason and a goal ("send that customer a
curtailment notice"), never as click instructions ("press Send"). Cover the four parts: the decision,
the evidence, the rejected alternative (step-by-step instructions) and why they would hide whether the
screen is findable, and how you checked it (the pilot in Section 6: did the participant know what to do
from the scenario alone). Do not reuse another member's decision.
