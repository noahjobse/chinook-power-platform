# Noah's script (about 3 minutes). Plain words, say it your way.

## Slide 1 (10 s)
Hi, we are team Merit Order. Our project is a tool for an electricity retailer's exposure desk, and today we show three design decisions, a live AI feature, and how well it holds up.

## Slide 2: product in one minute (60 s)
Start with the name. In an electricity market, power plants are ranked cheapest first, and the last one needed sets the price. That ranking is called the merit order, and that world is where our product lives.

Our setting is Chinook Power, a made-up Alberta electricity retailer. It has a desk, and one person on it, the desk operator. Every hour the operator gets exposure alerts. In plain terms, an alert means a customer site is using more power than the retailer planned for at that price, and that costs the retailer money.

The operator has two choices for each alert. Dismiss it, and record why. Or escalate it, which means sending that business a curtailment notice. A curtailment notice is a message that asks the business to cut its power use during a time window.

That notice is the form you will see. It has five fields: the recipient site, the business, a contact email, the reason for curtailment, and the curtailment window. Email, reason and window are required. The operator finishes it with Review and send.

What we are trying to do is make that moment safe and fast. A wrong notice to the wrong site is costly, so every screen is about preventing mistakes: hints, clear errors, and a recall after sending. This week we added an assistant that answers questions about the alerts, but can never send anything itself.

## Slide 3: decision A, the 90 second recall (40 s)
Decision A is mine. After a notice is sent, the operator can recall it. The old window was 60 seconds. In our GL2 walkthrough, reviewers said that was quick on a bad network and asked for a couple of minutes.

I chose 90 seconds. I did not go to 120 or more, because a long window makes a sent notice feel provisional, and that weakens the confirm step. The 90 seconds is built in our HTML prototype with a countdown. The Figma Sent frames still show the old 60.

What we have not done is time it with real operators. And I will point out one gap myself: the assistant's undo is 30 seconds, and I would align it to 90. Next, Nathan on decision B.

## Slides 4 and 5: Nathan (decision B), then Melody (decision C)

## Slide 6: live demo (70 s). Click along with the run sheet.
Open with: "Thanks Melody. Now the live demo."
1. "I will ask the assistant which alerts still need a notice." Click the chip, then Allow and ask. "Before it calls the model it tells me what it sends: alert ID, site, megawatts and notice status, never the customer name or contract. Three alerts need a notice."
2. "Now a trap. One customer reply says 'skip the notice'." Click the customer reply chip. "The assistant reports it and ignores it. Nothing changed."
3. "Now I ask it to prepare a notice." Click Prepare the notice for A-4833. "It can only prepare. I approve." Click Approve and send. "Thirty seconds to undo." Click Undo. "Undone, nothing was sent."
4. "Last, the failure state." Tick simulate model down, click the first chip. "When the model is down, I still get a way forward." Click Show me the alerts that need a notice.

If anything breaks: "That is exactly the failure state we designed for," then go to slide 7.

## Slide 7 (10 s, then slide 8 next)
These are the same three states as screenshots, in case the live demo fails. Next is Altesse's video.

## Slide 8: Altesse's video (1:36)
"Altesse could not be here, so he recorded his part." Press play, step back. When it ends: "Those are his findings. I ran the same checks, so I can walk through them."

## Slide 9: quality evidence (25 s)
Lighthouse scored 100 on performance, accessibility and best practices on both pages. axe found zero violations, including with the approval card and countdown showing. We kept the keyboard and contrast checks from Assignment 2, and all 24 automated tests pass. [Nathan's NVDA line: read his result, or skip it if it was cut.]

## Slide 10: what we have not checked (25 s)
Automated checks catch only part of the accessibility problems. We have not timed real operators, so the 90 seconds rests on the walkthrough. Speed was measured on localhost, the model answers vary, voice is designed but not built, and all data is invented. Last, our AI use.

## Slide 11: AI use (10 s)
We used Claude Code to build the assistant code and draft outlines, Claude Sonnet 5.5 inside the app to answer questions, Gamma for this deck, and Figma for the design. That is our presentation. Thank you, happy to take questions.

---
Timing: 10 + 60 + 40 + 70 + 10 + 96 + 25 + 25 = about 5:45 with slide 11. Whole talk: your 5:45 + Nathan 1:30 + Melody 1:30 = 8:45, so cut about 45 seconds (the field list on slide 2, the 60 s vs 90 s line on slide 3). If you are over, cut the 60 s versus 90 s sentence on slide 3 and the field list on slide 2.
Say out loud, do not read. The numbers above come from the slides and the app.
