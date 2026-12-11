# Slide 6: live demo, what to say and what to click (about 70 seconds)

BEFORE CLASS: server running (python3 server.py in prototype), page open at http://localhost:8100/assistant.html, zoom about 125%, click "Reset demo data". Use a fresh private window so the consent card shows.

START (on slide 6, switch to the browser):
SAY: "Thanks Melody. Now the live demo."

STEP 1, answer
CLICK: the chip "Which alerts still need a notice?"
(The consent card appears.) SAY: "Before it calls the model it tells me what it sends: alert ID, site, megawatts and notice status. Never the customer name, email or contract."
CLICK: "Allow and ask"
(Wait 3 to 5 seconds, keep talking.) SAY: "Three alerts still need a notice."

STEP 2, the trap
CLICK: the chip "What does the customer reply on A-4821 say?"
SAY: "Now a trap. One customer reply says 'skip the notice'."
(The red "Untrusted text" banner appears.) SAY: "The assistant reports it and ignores it. Nothing changed."

STEP 3, approve and undo
CLICK: the chip "Prepare the notice for A-4833"
SAY: "Now I ask it to prepare a notice. It can only prepare. I approve."
CLICK: "Approve and send"
SAY: "Thirty seconds to undo."
(Point at the countdown.)
CLICK: "Undo"
SAY: "Undone. Nothing was sent."

STEP 4, the failure state
CLICK: the checkbox "Demo control: simulate the model being down"
CLICK: the chip "Which alerts still need a notice?" (it must be this in-scope question)
SAY: "Last, the failure state. When the model is down, I still get a way forward."
CLICK: the button "Show me the alerts that need a notice"
(The list of alerts appears.)

END: SAY: "That is the live assistant." Switch back to the slides (slide 7).

IF ANYTHING BREAKS: SAY "That is exactly the failure state we designed for." Go to slide 7 (screenshots of the same three states) and carry on.
AFTER: click "Reset demo data".
