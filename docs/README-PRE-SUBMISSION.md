> Historical root README snapshot. Relative links in the preserved text refer to the repository root; use the current root README for the final setup and submission links.

# CrashTest AI

Public Render demo: [deployment and spending safeguards](docs/PUBLIC-DEMO-DEPLOY.md). Judges open the website without a login. Synthetic questions, anonymous browser sessions, CSRF and artifact ownership keep visitors' saved decisions separate. Operator integrations remain protected or disabled. Render Free storage and local counters are temporary; a separately capped OpenRouter key is mandatory before public paid requests. Local Qwen and the legacy private jury mode remain available for development and regression tests.

The recorded “how to start udyam registration” defect is corrected: the exact captured fee instruction is now a source-linked conflict; the complete response remains REVIEW with independently checked limited guidance. See [release evidence](evidence/render-release/jam-final.json) and [actual verification receipt](evidence/render-release/validation.json). Paid cloud inference and an actual Render deployment are not claimed without their observed smoke checks.

A local verification gateway for Udyam preparation advice, with a citizen application and an investigation lab. Built for Tara Chand's GHCI 2027 PS 3 submission.

A real model responds, the shared gate checks supported claims against reviewed official excerpts and stated resources, then returns checked, corrected or explicitly limited guidance. It stores the original answer and evidence. The app prepares a checklist and opens the official destination.

![Citizen processing with actual observed stage labels, authored E2E configuration](evidence/product-polish/loading-1440.png)

## What the evidence supports

- Exact source-linked conflicts, including an archived real model fee error that the current deterministic recheck withholds.
- A recorded genuine local response corrected and rechecked under its archived revision.
- An independently searched modeled alternative for an archived response blocked by offline constraints.
- Current wrong-service abstention and a real citizen/API product flow.
- Reproducible records, finite-model replay, spending controls and blind human-review tools.

[Jury claims and reproduction evidence](JURY_EVIDENCE.md) · [Three demonstrations](evidence/scientific-readiness/demonstrations.json)

## Current reliability development revision

The latest [source-review correction report](docs/CODE-REVIEW-RESULTS.md) reproduces and fixes conflicting question/profile connectivity, aligns citizen actions and exports with checked delivery, isolates evaluation reports and corrects exact-cohort usefulness denominators. The [current runbook](docs/CODE-REVIEW-RUNBOOK.md) supersedes earlier unexecuted experiment commands. New manifests require separate approval; no new paid study has run. Initial official-source GETs returned HTTP 503; later real local inference captured recovered matching HTTP 200 evidence and delivered REVIEW/PARTIAL. Both outcomes are preserved.

Follow [JURY-QUICKSTART.md](docs/JURY-QUICKSTART.md) for a local demonstration. Saved held and development aggregates load from committed evidence on a fresh checkout without a private database or invented annotations.

![Actual saved local Qwen citizen result, REVIEW with separately checked limited guidance](evidence/code-review-v1/live-local-390.png)

The rc.2 held evidence below is preserved. The revised verifier adds an independent delivery assessment: COMPLETE, PARTIAL or WITHHELD, alongside the original answer's verdict. Limited guidance never turns REVIEW into PASS. Every limited statement is recompiled against current official evidence, workflow relevance and the same resource constraints. Unknown issues stay visible.

On 14 archived development model records, whole-answer outcomes remain 12 REVIEW and 2 REPAIRED. Six REVIEW records now have explicit separately checked limited guidance. Among 23 authored controls, four positive cases move from REVIEW to PASS. These are engineering observations, not independent accuracy or human usefulness estimates. A fixed three-question fresh local Qwen smoke returned three REVIEW/PARTIAL decisions; all original responses are saved.

[Development taxonomy and exact limitations](docs/USEFUL-DELIVERY.md) · [Paired development report](evidence/useful-delivery-v1/development-summary-release.json) · [Labeled demonstrations](evidence/useful-delivery-v1/demonstrations.json) · [Run and review commands](docs/USEFUL-DELIVERY-RUNBOOK.md)

The new development review forms are ready privately at data/useful-delivery-review-v1/A.html and B.html. All 540 fields across 60 items remain pending. These are separate from the historical held review, and no human ratings have been invented.

![Separately checked limited guidance, explicitly authored E2E configuration](evidence/useful-delivery-v1/browser-final/partial-390.png)

The four-arm runner is implemented and tested; its final four-case configuration still needs explicit approval of its USD 0.74 cap. The stronger-model study is a separate unexecuted proposal with at most 40 calls / USD 1.05. A separate 12-case post-freeze candidate is sealed and unexecuted, with external review of independent authorship and family separation pending. None of these are new independently scored results.

## Scientific status

| Item | Recorded state |
| --- | --- |
| Held configuration | Approved v3 fingerprint preserved, USD 6.46 aggregate ceiling |
| Held inference | 70 recorded cases, 109 adapter calls, zero uncertain calls |
| Genuine model questions | 37 REVIEW, 6 ERROR, zero checked deliveries among 43 attempts |
| Authored controls | 2 REPAIRED, 25 REVIEW among 27 controls |
| Human review | 945 held fields pending across 105 distinct review items; development review remains separate |
| Independent accuracy, unsafe-risk reduction and accessibility gap | Pending / N/A |
| Second-model and official-excerpt comparators | Separate predeclared development study, inference pending |
| Authenticated OpenRouter connectivity | Verified HTTP 200; held calls used the approved routes |
| Provider charges | USD 0.013434811 reported; two calls have unknown cost, so complete actual cost is unavailable |
| Historical model and source evidence | Preserved with recorded origins and observation times |

The interface's compiler counts describe observed detector classifications. Human precision and safety scores require independent review. A model ranking is unavailable.

[Exact held outcomes, errors and interpretation](docs/SCIENTIFIC-RESULTS.md) · [Aggregate report](evidence/scientific-readiness/held-scores.json) · [Integrity receipt](evidence/scientific-readiness/held-receipt.json)

![Actual saved held report, human review pending](evidence/scientific-readiness/held-screens/benchmarks-pending-1440.png)

## Architecture

```mermaid
flowchart LR
  Citizen[Citizen app] --> Jobs[Persisted local jobs]
  Client[External REST client] --> Gate[Shared decision service]
  Jobs --> Gate
  Gate --> Model[Local Qwen or configured OpenRouter]
  Gate --> Checks[Typed claims and approved official evidence]
  Checks --> Oracle[Finite resource model and search]
  Oracle --> Repair[Scoped correction and recheck]
  Checks --> Decision[Checked or limited answer]
  Repair --> Decision
  Decision --> Store[SQLite evidence and replay]
  Store --> Review[Independent human review and reports]
```

## Run locally on Windows

Use Python 3.12, uv, Node with npm and installed Chrome. From the repository root run the following. The model installer downloads and verifies the local model assets.

```powershell
uv venv --python 3.12
uv pip sync requirements.txt
npm.cmd --prefix frontend ci --no-audit --no-fund
npm.cmd --prefix frontend run build
.venv/Scripts/python.exe scripts/local_model.py
```

In a second terminal start the app. Open http://127.0.0.1:8000/.

```powershell
.venv/Scripts/python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Keep it loopback-only with one backend worker. Store credentials in an ignored .env. Use synthetic inputs. The shared local history has no account isolation. Model responses and human labels can contain sensitive material and need private handling.

## Verify and demonstrate

```powershell
.venv/Scripts/python.exe -m pytest tests -q
$env:CRASH_E2E_FIXTURES='1'
npm.cmd --prefix frontend test -- --reporter=list
Remove-Item Env:CRASH_E2E_FIXTURES
.venv/Scripts/python.exe scripts/replay_all.py tmp/new-replay.json
.venv/Scripts/python.exe scripts/jury_demos.py tmp/new-demonstrations.json
```

The fixture suite uses authored providers and observations in separate temporary storage. For genuine local browser checks unset the fixture variable, start the normal app and local model, set CRASH_TEST_URL and run the same test command. Source and provider failures remain evidence.

[Four-minute walkthrough and outage fallback](docs/COMPETITION-DEMO.md) · [Detailed setup/API guide](docs/ENGINEERING-GUIDE.md) · [Operational design](docs/PRODUCT-POLISH.md)

## Evaluate independently

The approved [frozen v3 run](evaluation/v3/README.md) is complete. Its private forms are data/held-review-v3/A.html and B.html. Score that historical run using its restored rc.2 checkout as described in [the current runbook](docs/USEFUL-DELIVERY-RUNBOOK.md). Existing development forms are practice material. The [comparator development protocol](docs/COMPARISON-DEV-v1.md) needs separate paid approval.

Refresh the current screen from validated saved outputs with publish_scores.py. Use a new output file. The activate option archives the previous served report before selecting the new one.

```powershell
.venv/Scripts/python.exe scripts/publish_scores.py tmp/new-display-report.json evidence/benchmark-runner/access-dev evidence/benchmark-runner/original-dev --activate
```

## Scope and limits

Five reviewed Udyam topics, bounded English question/claim recognition and provisional Hindi/Hinglish companions are supported. Relevant unfamiliar phrasing may receive REVIEW. The oracle models reaching a starting point under explicit assumptions. Government eligibility, submission, appointments, completion and citizen outcomes are outside that model.

[Complete limitations](docs/FINAL-LIMITATIONS.md) · [Native-language review sheet](docs/NATIVE-REVIEW.md) · [Official portal](https://www.udyamregistration.gov.in/) · [Official information](https://www.udyamregistration.gov.in/Important.aspx)

Release evidence preserves successful, failed and inconclusive outcomes. Independent human judgments and final comparative findings remain pending.
