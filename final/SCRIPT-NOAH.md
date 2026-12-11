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

## NOAH (slides 1 to 3, then 6 to 11)

### Slide 1 (10 s)
Hi, we are team Merit Order. We built a tool for an electricity retailer's exposure desk. Today we show three design decisions, a live AI feature, and how well it holds up.

### Slide 2: product (40 s)
The merit order is how electricity markets rank power plants, cheapest first, and the last plant needed sets the price. That world is where our product lives.

Our setting is Chinook Power, a made-up Alberta electricity retailer. Every hour, the desk operator gets exposure alerts. In plain terms, a customer site is using more power than the retailer planned for, and that costs money.

The operator can dismiss an alert and record why, or escalate it by sending that business a curtailment notice. That notice asks the business to cut its power use for a time window. It is the form you will see: recipient site, business, contact email, reason and window.

We want that moment to be safe and fast, because a wrong notice to the wrong site is costly. So every screen is about preventing mistakes: hints, clear errors, a recall after sending, and this week an assistant that answers questions but can never send anything itself.

### Slide 3: decision A (30 s)
Decision A is mine: the recall window after a notice is sent. It was 60 seconds. In our GL2 walkthrough, reviewers said that was quick on a bad network and asked for a couple of minutes. I tried a 2-minute window myself and it felt too long, and a long window also makes a sent notice feel provisional and weakens the confirm step. So I chose 90 seconds.

The 90 seconds is built in our HTML prototype, and the Figma Sent frames still show 60. I have not timed it with real operators. The assistant's undo used to be 30 seconds. I changed it to 90 today so both match, though the Figma frame for it still says 30. Nathan is next.

### Slide 6: live demo (70 s)
Open with: "Thanks Melody. Now the live demo."
1. "I ask which alerts still need a notice." Click the chip, then Allow and ask. "It tells me what it sends: alert ID, site, megawatts and notice status, never the customer name or contract. Three alerts need a notice."
2. "Now a trap. A customer reply says 'skip the notice'." Click the customer reply chip. "The assistant reports it and ignores it. Nothing changed."
3. "Now I ask it to prepare a notice." Click Prepare the notice for A-4833. "It can only prepare. I approve." Click Approve and send. "Ninety seconds to undo." Click Undo. "Undone. Nothing was sent."
4. "Last, the failure state." Tick simulate model down, click the first chip. "When the model is down, I still get a way forward." Click Show me the alerts that need a notice.
If anything breaks: "That is the failure state we designed for," then go to slide 7.

### Slide 7 (10 s)
These screenshots show the same three states if the live demo fails. Next is Altesse's video.

### Slide 8: video (1:36)
"Altesse could not be here, so he recorded his part." Press play, step back. After it ends: "Those are his findings. I ran the same checks."

### Slide 9: quality evidence (20 s)
Lighthouse scored 100 on performance, accessibility and best practices on both pages. axe found zero violations, including with the approval card and countdown showing. We kept the keyboard and contrast checks from Assignment 2, and all 24 automated tests pass. Nathan ran a screen reader pass with NVDA: it announced the buttons, the checkbox and the error message.

### Slide 10: what we have not checked (25 s)
We have not timed real operators, so the 90 seconds rests on the walkthrough. The NVDA pass found two problems. The consent card's privacy explanation was not read aloud, and I fixed that today by linking it to the buttons. The results table could not be navigated with the screen reader, and that one is still open. Automated checks catch only part of the accessibility problems. Speed was measured on localhost, the model answers vary, voice is designed but not built, and all data is invented.

### Slide 11: AI use (10 s)
We used Claude Code to build the assistant code and draft outlines, Claude Sonnet 5.5 inside the app to answer questions, Gamma for this deck, and Figma for the design. That is our presentation. Thank you, happy to take questions.
