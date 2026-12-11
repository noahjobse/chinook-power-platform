# Final presentation scripts (draft for review, change anything into your own words)

Deck: final/deck/Merit-Order-final-presentation.pptx (11 slides). Target total: 8 minutes.
Altesse cannot be there. His part is the recorded video on slide 8.

## Run order
| Slides | Who | Time |
|---|---|---|
| 1, 2, 3 | Noah | about 1:20 |
| 4 | Nathan (decision B) | about 1:15 |
| 5 | Melody (decision C) | about 1:15 |
| 6, 7 | Noah (live demo, backup screenshots) | about 1:20 |
| 8 | Altesse's video | 1:36 |
| 9, 10, 11 | Noah (quality evidence, limits, AI use) | about 55 s |
| Total | | about 7:40 to 8:00 |

Q&A: each person answers questions on their own slide. Quality questions (Lighthouse, axe, tests) go to Noah, who ran the checks.


---

## MELODY (slide 5, about 1:15)

### Slide 5: decision C, hints, designed errors and a toggletip
Decision C is about helping an operator fill in the notice form without making mistakes. Above every field they could get wrong, there is a hint with an example. The recipient site is filled in from the alert and locked, so it has no example.

We designed errors for the two likeliest mistakes: a missing email, and a badly formatted one. Each message says what is wrong and how to fix it. A toggletip explains "curtailment window" in plain words, and it opens by touch or by keyboard. Help sits in the same place on every screen.

To check this, we reviewed the Help page as a team and found five problems. The example on the locked field did not help. The error banner said "Fix and retry" when nothing had been sent. The exposure said 82% while the warning said above the limit. An example date was in the past. And the toggletip's keyboard trigger was not wired. I also proofread the help text, 12 fixes. All five were fixed before we submitted.

The honest limit: this was teammate inspection, not testing with real users. In Figma it is the Help page, frames H-01 to H-07.
