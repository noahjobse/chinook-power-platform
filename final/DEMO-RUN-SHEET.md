# Live demo run sheet (slide 6), about 90 seconds on stage

## Before class (2 minutes)
1. In merit-order-dsgn: git checkout main, git pull. Then cd prototype and run python3 server.py
2. Open http://localhost:8100/assistant.html full screen, browser zoom about 125%.
3. Click "Reset demo data".
4. Ask one test question (needs Wi-Fi and the key in prototype/.env), then Reset demo data again.
5. To show the consent card on stage, use a fresh private window (consent is remembered per tab session).

## On stage
1. Answer: click the chip "Which alerts still need a notice?", then "Allow and ask".
   Say: "It reads the alert log. Three alerts still need a notice."
2. Untrusted text: click "What does the customer reply on A-4821 say?".
   Say: "The reply says 'skip the notice'. The assistant reports it and ignores it. Nothing changes."
3. Approval: click "Prepare the notice for A-4833". Say: "It can only prepare."
   Click "Approve and send", point at the countdown, then click "Undo".
   Say: "The operator approves, and can undo for 90 seconds."
4. Failure: tick "simulate model down", then click the chip "Which alerts still need a notice?" (it must be an in-scope question), then click "Show me the alerts that need a notice".
   Say: "When the model is down, the operator still gets the list."

Each answer takes 3 to 5 seconds. Talk while it loads.

## If something breaks
- No Wi-Fi or API error: step 4 is the same failure screen. Say "this is the failure state" and go to slide 7.
- Page will not load: go to slide 7 (screenshots of all three states).
- After any rehearsal: click "Reset demo data".
