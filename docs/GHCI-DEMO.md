# GHCI four-minute local demonstration

Prepare on the trusted demo machine using the README clean install. Start Qwen and the app on loopback. Open /api/status and confirm the model is ready. Load /, /live and /benchmarks in separate tabs. Keep the archived JSON and captures available locally. Use synthetic inputs only. A fresh run can return any verdict.

| Elapsed time | Action and evidence to show |
| --- | --- |
| 0:00–1:00 | In the citizen app select English and limited connectivity. Ask “Do I need to pay a registration fee for Udyam registration?” Show the actual decision, unknowns and official link. Check one preparation step and download the checklist. |
| 1:00–2:00 | In Live Guard select the authored negative control and run checks. Read the exact fee and upload spans and official excerpts. Show the returned guidance and revision check, then open View decision and export the original and delivered text. |
| 2:00–3:00 | In a terminal run `.venv/Scripts/python.exe scripts/replay.py evidence/benchmark-runner/access-dev`. Show the four stored traces. In Benchmarks choose access-v1 and Route feasibility. Explain the two observed pairs and zero eligible gap denominator. |
| 3:00–4:00 | Switch to Reliability and show pending human labels. Compare evidence/workflow-boundary-dev.json with evidence/boundary-correction/after.json to show the corrected wrong-service abstention. Close with the bounded Udyam scope, provisional translations and what needs independent validation. |

If a model or site is unavailable, show the actual error and open the saved [Live Guard capture](../evidence/ui-refinement/after/guard-1440.png) and [local development artifacts](../evidence/benchmark-runner/original-dev). Introduce them explicitly as recordings. The demo needs no cloud account and performs no government submission.
