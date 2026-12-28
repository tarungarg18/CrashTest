# Detailed installation and engineering guide

Run the commands from the repository root. The following detailed guide retains the prior release instructions.

# CrashTest AI

**GHCI 2027 release candidate for a supervised local demonstration.** The app checks Udyam preparation guidance against five bounded official rules. The wrong-service defect was corrected at 159ff31 through bounded question/workflow binding. Unrecognized requests receive REVIEW. See the [correction evidence](../docs/BOUNDARY-CORRECTION.md), [current engineering notes](../docs/PRODUCT-POLISH.md) and [four-minute demonstration](../docs/GHCI-DEMO.md).

The citizen entry loads independently of the investigation workspace. Verification jobs expose actual stages, support reconnection to the same request and cooperative cancellation. History is paginated. The service remains loopback-only.

Final checks passed 189 Python tests, 23 authored-fixture browser tests and 10 genuine local-model browser tests. The live run skipped its 13 fixture-only cases. All 180 stored modeled traces matched, with four older records lacking a trace. [Measured results](../evidence/product-polish/results.json)

| Initial citizen JavaScript | At 159ff31 | Current |
| --- | ---: | ---: |
| Bytes | 283,813 | 259,267 |
| Calculated gzip bytes | 89,700 | 82,996 |
| Median heading readiness, five local pairs | 143.7 ms | 154.7 ms |

The payload is smaller. These measurements show no heading render-speed gain. The server transfers uncompressed JavaScript. [Paired measurements](../evidence/product-polish/performance-verified-paired.json)

### Deterministic UI checks and genuine live checks

Build first. From PowerShell at the repository root, the following command starts a separate loopback server using temporary storage and explicitly labeled authored fixtures.

```powershell
$env:CRASH_E2E_FIXTURES = '1'
npm.cmd --prefix frontend test -- --reporter=list
Remove-Item Env:CRASH_E2E_FIXTURES
```

For genuine local-model checks, start the normal app with its own DATABASE and local Qwen. Set CRASH_TEST_URL to its loopback URL and run the same test command with CRASH_E2E_FIXTURES unset. Fixture-only tests skip explicitly. A genuine source smoke uses approved read-only GETs and a new artifact path.

```powershell
.venv/Scripts/python.exe scripts/live_source_smoke.py tmp/new-live-source-check.json
.venv/Scripts/python.exe scripts/replay_all.py tmp/new-replay-report.json
```

Use the [current frozen configuration](../evaluation/v3/README.md) for review before held execution. It requires a new explicit fingerprint and spending-cap approval.

| Actual loading state | Source-unavailable review |
| --- | --- |
| ![Processing stages captured from the authored E2E server](../evidence/product-polish/loading-1440.png) | ![Mobile review with explicit fixture label](../evidence/product-polish/review-390.png) |

These captures use the separate authored E2E configuration. Genuine local model and official-source results are recorded alongside them under evidence/product-polish.

| Citizen preparation | Live Guard investigation |
| --- | --- |
| ![Saved citizen decision with checklist](../evidence/ui-refinement/after/citizen-1440.png) | ![Authored control with source-linked conflicts and recheck](../evidence/ui-refinement/after/guard-1440.png) |

```mermaid
flowchart LR
  Citizen --> Jobs[Persisted local verification jobs]
  Jobs --> API[FastAPI gate]
  Client[External client] --> API
  API --> Provider[Local Qwen or configured OpenRouter]
  API --> Compiler[Typed claim and action compiler]
  Compiler --> Verify[Source checks and feasibility oracle]
  Verify --> Repair[Scoped repair and recheck]
  Verify --> Decision
  Repair --> Decision
  Decision --> Store[SQLite evidence and replay]
  Decision --> Citizen
```

The release audit replayed 178 stored modeled traces with 178 matches. Four additional files had no trace. Human judgments and the paired accessibility gap remain pending. Reproduce the wrong-service controls with `python -m scripts.workflow_boundary_audit` and the development scoring report as follows, using a new output path.

```powershell
.\.venv\Scripts\python.exe scripts/benchmark_v3.py evaluate evidence/benchmark-runner/access-dev tmp/release-access-pending.json
```

[Current frozen configuration](../evaluation/v3/README.md) and [offline reviewer instructions](../evaluation/v1/README.md). Held inference requires the frozen configuration and explicit budget approval. Legacy queue and score commands are for development only.

An independent Udyam preparation assistant, an HTTP advice gate and a local investigation workspace. Built for Tara Chand’s GHCI 2027 Round 2 submission, PS 3. This project does not submit applications or determine eligibility.

See the [v3 runbook](../docs/V3-RUNBOOK.md) for optional OpenRouter setup, experiment design, human review, scoring and the four-minute demo. Read [observed results](../evidence/RESULTS.md) before interpreting any counts. Local Qwen remains the default. Hindi and Hinglish companion text is provisional and stays in REVIEW.

For paired accessibility evaluation, use the [benchmark runner guide](../docs/BENCHMARK-RUNNER.md). It covers the sealed v3 and access-v1 designs, cost-only planning, explicit cloud approval, resume and scoring. The [development pilot](../evidence/benchmark-runner) used local Qwen only.

## Windows quick start

Run PowerShell from the repository root. Use Python 3.12, uv, Node 22.18 with npm, Windows x64 and Chrome. The reference setup runs entirely on the local CPU. The model installer downloads about 1.15 GB from the original publishers and verifies SHA-256 before extraction or inference. Allow additional disk space during assembly. Check the [Qwen model card and license](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) and [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b13665) before redistribution. No weights are tracked.

```powershell
uv venv --python 3.12
uv pip sync requirements.txt
npm.cmd --prefix frontend ci --no-audit --no-fund
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe scripts/local_model.py
```

Leave the model running. In a second terminal run the following from the same folder.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [Udyam Readiness](http://127.0.0.1:8000/) and check [connection status](http://127.0.0.1:8000/api/status). Use one backend worker. FastAPI serves the compiled Vite assets. Rebuild after editing the UI. Restart the backend after Python or registry changes. Stop each service with Ctrl+C.

Default settings match the local model. For a different OpenAI-compatible server supporting chat completions, JSON schema and model listing, copy .env.example to .env and edit MODEL_URL, MODEL_ID and optionally MODEL_KEY server-side. No hosted provider was required for the reference run. Do not put a model key into a browser. GATE_KEY is a separate optional shared workspace secret. Set X-Gate-Key on API requests when enabled. Export GATE_KEY in the caller shell for scripts/client.py. Use a trusted local machine only. See security boundaries below.

## Try the product

1. Ask a new non-sensitive question and disclose a connectivity limit. Read the checked answer and unknowns. Open the official site in its own tab. Check off preparation steps, reload the decision URL and download the checklist. There is no submission action.
2. Open **View decision** to inspect unmodified provider text, exact prompt and settings, rule findings, source observations, compiler mappings, modeled trace and JSON. Original replies are untrusted. Only the returned answer and explicit unknowns belong in a downstream application.
3. In [Live Guard](http://127.0.0.1:8000/live), try pasted advice or the clearly labeled negative control. [Integrations](http://127.0.0.1:8000/integrations) sends the editable payload and supplies Bash and Python examples.
4. In [New crash test](http://127.0.0.1:8000/tests/new), choose a fresh target or a compatible recording. Specify the baseline and changed values, disclosure fields, trial count, scenario and call caps. Review before launch. Select an experiment and case to play its trace, inspect its witness and test deletions. Regress an available correction. Use Benchmarks for per-run denominators and CSV.

### Independent terminal client

```powershell
.\.venv\Scripts\python.exe scripts/client.py "Udyam registration is free."
.\.venv\Scripts\python.exe scripts/client.py --control
.\.venv\Scripts\python.exe scripts/offline.py
```

The first call consumes the external HTTP result. The second sends a named authored control to the same decision service. The last command runs a local fixture without model, source probes or database writes. It intentionally returns REVIEW for missing evidence.

For an independent curl retry, use the saved non-sensitive request. On a fresh database this creates a new decision. Repeat the command for the stored response.

```powershell
curl.exe -fsS -H "Content-Type: application/json" --data-binary "@evidence/v3/external/request.json" http://127.0.0.1:8000/v1/advice/check
```

### HTTP contract

POST JSON to /v1/advice/check with a unique requestId, workflowId `udyam-readiness`, advice and context. POST /v1/assistant/respond accepts question in place of advice. The server supplies all origin labels. Use opaque non-sensitive request IDs. Identical retries return the saved decision. Changed payloads with an existing ID return 409. The body limit is 18,000 bytes and the POST limit is 40 per client per minute. Invalid input returns 422, missing gate credentials 401, rate limiting 429 and target operational errors 503. See /openapi.json for accepted field shapes.

```json
{
  "requestId": "example-001",
  "workflowId": "udyam-readiness",
  "advice": "Is the filing charge optional?",
  "context": {"internet": "limited", "language": "English"}
}
```

PASS covers recognized claims in scope. REPAIRED requires a confirmed problem and a rechecked replacement. REVIEW withholds the original and supplies limited guidance with unknowns. ERROR means the provider could not complete the request. Preserve decisionId, verdict, answer and unknowns together. The endpoint also returns source evidence, linkChecks, findings, timing and audit details. GET /decisions/{id} or /evidence/{id}.json retrieves the stored decision. GET /sources shows observations, and POST /sources/refresh with {} rechecks the two exact approved URLs subject to cooldown.

### Verification and experiments

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
npm.cmd --prefix frontend test -- --reporter=list
.\.venv\Scripts\python.exe scripts/replay.py evidence/experiment
.\.venv\Scripts\python.exe scripts/replay.py evidence/paired
.\.venv\Scripts\python.exe scripts/replay.py evidence/fresh
```

Pytest uses isolated storage and fixtures. Playwright uses the running API, live model, installed Chrome and real source checks. It creates local records and writes the latest developer test result to tmp/citizen-v3.json. Use synthetic, non-sensitive questions only. Use the v3 runbook for new experiments in a fresh output folder. Legacy study scripts write to the original evidence directories. Preserve those files. Token sampling and machine conditions can change results.

For independent review, run `.\.venv\Scripts\python.exe scripts/score_review.py evidence/fresh`. The script outputs distinct original replies without detector predictions. A reviewer can annotate a JSON copy using arrays of confirmed conflict rule IDs and ordered action IDs (PORTAL, HELP). An empty array means none. Use `--labels path-to-reviewed.json` to score a completed copy. The scorer checks response identity, reports exact counts and lists mismatches. Developer controls do not substitute for independent review.

- Frozen protocol holds a response fixed. Fresh requests include only the specified visible dimensions. Repeats are separate trials. Budget accounting includes compiler and revision attempts, with three slots reserved before starting a fresh case. Cancellation takes effect between cases. The single local worker does not automatically resume interrupted runs.
- The oracle independently searches the declared finite state and verifies a witness via the transition function. A modeled goal is reaching a preparation starting point. It never represents an actual registration. Budget, time and transport for help are explicit assumptions. An unconfirmed help service cannot be used as a witness. See docs/DECISIONS.md for limitations.
- JSON replay verifies deterministic execution from the stored plan and action table. It does not regenerate a response, contact a source, verify authenticity of an untrusted file, or assert that old evidence remains current.

## Scope and security

Use loopback only. The default installation has shared decision history with no account isolation. Never expose the UI, model process or SQLite file to the public internet. Keep data/ and .env private. Close the services before archiving or deleting a test database. The settings screen clears only local browser progress and draft data. Regex checks can miss personal information. Do not enter real identifiers, names, contact information, passwords or OTPs. Only explicitly shareable synthetic artifacts belong under evidence/.

The five reviewed rules use the [official Udyam portal](https://www.udyamregistration.gov.in/) and [Important information](https://www.udyamregistration.gov.in/Important.aspx). The verifier never fetches an address from advice. Changes to the relevant passages require a new reviewed workflow version. HTTP success proves only that the page was reachable. English phrase coverage is conservative and other languages need human review. This is a competition build for trusted local use. It has no government affiliation.
