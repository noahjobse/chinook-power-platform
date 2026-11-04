# Individual Decision Record — Noah Jobse

**Decision owned:** the length of the recall window on the Sent screen (F-09).

I set the recall window to **90 seconds**. The GL2 walkthrough (session s-9c2a) gave two signals: the existing 60-second window was "quick on a bad network," and the reviewers asked to "bump it to a couple of minutes." Taking "a couple of minutes" literally (120 seconds or more) was the obvious alternative, and I rejected it. A curtailment recall is an immediate "I just sent the wrong one" correction, not a long reconsideration, and a two-minute countdown invites the operator to wait and treat a sent notice as provisional, which undermines the confirm step (04 Confirm) we deliberately built. Ninety seconds roughly doubles the slack on a slow network over the old 60 while keeping the window clearly an undo, not a hold.

I also made the time **legible** rather than only longer: a digital mm:ss countdown (the "checkout timer" the reviewers named), an amber "left — hurry" state at 20 seconds, and a milestone-only screen-reader announcement, so the length is felt, not guessed.

**How it was checked:** against WCAG 2.2.1 (Timing Adjustable) — the window is long enough to complete the task and each state is announced; the `?t=` URL parameter reproduces the expiring and closed states exactly for a retest. **Still unverified:** real operator behaviour on a live network, which needs a timed session (not run this cycle).

*(~235 words)*
