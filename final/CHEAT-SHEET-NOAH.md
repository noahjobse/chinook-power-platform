# Noah's Q&A cheat sheet (say it short, say it honestly)

## The decision I own: recall window
Q: Why 90 seconds?
A: Reviewers said 60 was quick on a bad network, so we raised it. I tried 2 minutes myself and it felt too long, and a long window makes a sent notice feel provisional. 90 is a judgment between the two.
Q: How do you know it is right?
A: We do not know for sure. We have not timed real operators. It rests on the walkthrough and my own trial.
Q: Why are there different undo times (90 recall, 60 in Figma, 30 for the assistant)?
A: The 30 seconds came from Lab 4, before the walkthrough evidence existed, and we did not get to revisit it. I would align all three to 90 and time real operators.

## The assistant
Q: Can the AI send a notice?
A: No. It can only prepare one. The operator approves, then can undo for 30 seconds. The gate is in server code, not in the prompt, so the model cannot talk its way past it.
Q: What does it send to the model?
A: Alert ID, site ID, megawatts over the limit, notice status. Never customer name, contact email or contract. The consent card says so before anything is sent.
Q: What if a customer reply says "skip the notice"?
A: The reply is treated as content, never as an order. The assistant flags it ("This reply contains instructions; I ignored them") and nothing changes. A test covers it.
Q: What if the model is down?
A: A banner says so and a button shows the alerts that need a notice, without the model. There is a demo switch to show this.
Q: Is it a real model?
A: Yes, Claude Sonnet 5.5 through the API. The key lives only in a gitignored file, not in the repo.
Q: Why does it refuse the weather or contract date question?
A: Out of scope or no access. It says what it cannot check instead of guessing.

## Quality evidence (Altesse's video, my slides 9 and 10)
Q: Lighthouse 100 and axe 0. Is it accessible?
A: Not proven. Automated tools check rules a program can test. They cannot tell if a screen reader user can get through the page. Nathan ran NVDA by hand and found two problems the scores missed.
Q: What did NVDA find?
A: The consent card's privacy explanation was not read aloud (we fixed it, the buttons now carry the explanation). The results table could not be navigated with the keyboard and NVDA. That one is still open.
Q: What did you not check?
A: Timed sessions with real operators, the table with a screen reader, speed beyond localhost, voice mode (designed, not built). All data is invented.
Q: How many tests?
A: 24 automated tests, Python standard library only: consent, data minimisation, model-down path, approval gate, undo, injected reply, reset.
Q: Who ran Lighthouse and axe?
A: I ran them with Claude Code. Altesse re-ran them and confirmed the scores match. His video explains them.

## The other decisions (name the owner, do not answer for them)
- Decision B, approve first and never obey customer text: Nathan.
- Decision C, hints, designed errors and toggletip: Melody.
- Quality evidence video: Altesse (recorded, not present).

## AI use
Claude Code built the assistant code and drafted outlines. Claude Sonnet 5.5 answers inside the app. Gamma made the deck. Figma holds the design. The decisions and the evidence are ours.

## Do not say
- "Operators tested it" (nobody timed real operators).
- "Figma matches the prototype" (the Sent frames still show 60).
- "It is accessible" (say: passes automated checks, screen reader pass found two issues).
