# Final Presentation and Evidence Defence: locked plan

Fri Dec 11 in class, 8 minutes, team of four. Worth 15%. Submit by 11:59 PM Fri: slides (PPTX or PDF) + Figma link (view access) + AI-use disclosure; each member submits a 300 to 400 word evidence memo (Word or PDF).
Marking (5 x 20): decisions and evidence, product and AI feature live (with one failure state), quality evidence and limits, evidence memo, defence answers.

## Decisions (made by Noah, Dec 9)
| # | Decision | Choice |
|---|---|---|
| 1 | Three decisions presented | A: recall window 90 s (A3, GL2 walkthrough s-9c2a, WCAG 2.2.1). B: approve-first for untrusted text (Lab 4 AI-10, Nathan's review). C: hints, designed errors and toggletip (A4 Help page) |
| 2 | AI feature live | In the working web app (`prototype/`), Figma "AI Feature" page as backup |
| 3 | What answers | Real Claude Haiku call (`claude-haiku-5-5`). Approval gate and 30 s Undo are server code, not prompt |
| 4 | API key | Noah's own personal key in `prototype/.env` (gitignored), never in chat or the repo |
| 5 | Failure state | Visible "Simulate model down" switch; the same code path handles real errors; one test |
| 6 | Quality evidence | Lighthouse and axe on the notice and assistant pages, A2 keyboard checks K1 to K7, contrast results, A3 acceptance runs, plus an NVDA pass on one flow. Honest limits: no measured user sessions, AI answers not evaluated at scale |
| 7 | Who presents | Noah ~3 min: product (1 min), decision A, live AI demo. Nathan ~1.5: decision B. Melody ~1.5: decision C. Altesse ~2: quality evidence and limits |
| 8 | Slides | Built in Gamma from an outline, exported as PPTX (about 8 to 9 slides) |
| 9 | Memos | Each member writes their own from `MEMO-TEMPLATE.md`; Claude drafts only Noah's |

## Order of work
1. Thu: Noah creates the key; Claude builds the assistant into `prototype/` (consent, answer, can't-check, model-down, untrusted-text approval).
2. Thu night: Altesse runs Lighthouse and axe on the working pages; Nathan runs the NVDA pass.
3. Fri morning: Gamma deck, memos, one rehearsal timed to 8 minutes.
4. Fri before class: slides and Figma link submitted; memos submitted by each member by 11:59 PM.

## AI use (one line per tool)
Claude Code (build, outline, memo draft for Noah); Gamma (deck); Figma (design); Claude Haiku inside the app.
