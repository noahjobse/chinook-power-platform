# Quality evidence (run Dec 10, 2026, on the working web app, localhost)

| Check | notice.html | assistant.html |
|---|---|---|
| Lighthouse 13, desktop: Performance | 100 | 100 |
| Lighthouse: Accessibility | 100 | 100 |
| Lighthouse: Best practices | 100 | 100 |
| LCP / TBT / CLS | 0.3 s / 0 ms / 0 | 0.3 s / 0 ms / 0 |
| axe-core 4.10.2, violations | 0 (33 checks passed) | 0 (38 passed, first screen; 41 passed with the approval card and with the countdown running) |
| Automated tests (`python3 -m unittest discover -s tests`) | | 24 pass: consent, data minimisation, model-down path, approval gate, 90 s undo, injected reply cannot act, reset |
| NVDA pass | | pending: Nathan |

Live checks in a real browser with the real model (claude-sonnet-5-5): answer + table; injected customer reply flagged and ignored, notice status unchanged; prepare, approve, countdown, Sent after 31 s; approve then Undo; "simulate model down" with the filtered-list fallback.

## Limits (say these out loud)
- Lighthouse and axe are automated and find only part of the accessibility problems; the NVDA pass covers one flow.
- No measured sessions with real desk operators: the 90 s recall window is justified by the GL2 walkthrough and WCAG 2.2.1, not timed in use.
- Performance was measured on localhost, not a hosted server, and the model call adds a few seconds that Lighthouse does not see.
- The model answers were tried on about a dozen prompts, not evaluated at scale. Answers can vary.
- Consent is stored in the browser, and the server trusts that flag (fine for a demo, not for production).
- Voice mode is designed in Figma (Lab 4) but not built in the web app: typed only.
- All data is invented.
