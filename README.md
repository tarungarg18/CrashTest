# CrashTest AI

An AI advice verification and repair gateway for **Udyam preparation**, built by Tara Chand for GHCI 2027 Round 2, PS 3.

**Live demo:** https://crashtest-ai-4qfc.onrender.com/
**Recorded example:** [/demo](https://crashtest-ai-4qfc.onrender.com/demo), verified live on the public release.
**Submission files:** [PowerPoint, video and checklist](submission/GHCI-Round2/).

The latest read-only check confirms Render is serving `a9852ae`. The new diagnostic identifies **KEY_UNLIMITED**: the configured OpenRouter key has no independent spending limit. The owner has chosen to keep that key unlimited, so paid public AI stays disabled under the retained safeguards. The recorded demo works. A separate capped demo key is an optional way to enable paid AI later without changing the existing key. No successful current-deployment cloud request is claimed. Deployment was observed externally; the coding agent did not change Render settings. [Observed status and operator steps](docs/FINAL-SUBMISSION-STATUS.md).

## Problem and distinctive approach

A plausible answer can still recommend a false fee or a route the user cannot use. CrashTest checks source-backed claims and modeled actions separately. The citizen app, protected external API and adversarial lab share one gate. Structured GenAI extraction proposes candidates; curated source rules and deterministic feasibility checks control delivery. Unknown or unsupported instructions remain REVIEW.

The read-only public example shows a **genuine archived local Qwen response**, its exact fee conflict, official excerpt, **offline recheck**, REVIEW/PARTIAL outcome and INCONCLUSIVE whole-route trace. It never appears as a fresh cloud response or successful repair. It is loaded from an explicitly reviewed sanitized artifact, not shared visitor history.

![Actual local release showing the genuine recording](submission/GHCI-Round2/screens/recorded-example.png)

## Architecture

```mermaid
flowchart LR
  A[Citizen app and protected client] --> G[Shared FastAPI gate]
  M[Configured target model] --> G
  G --> C[Typed claim and action compiler]
  C --> V[Curated official rules and source observations]
  C --> O[Deterministic execution and independent finite oracle]
  V --> D[Checked, limited, repaired or withheld delivery]
  O --> D
  D --> E[Visitor-scoped SQLite artifacts and trace]
```

React/TypeScript/Vite frontend; FastAPI/Pydantic backend; SQLite artifacts; pytest and Playwright. Deployed configuration pins **Qwen3 235B A22B 2507 / deepinfra/fp8** and **Mistral Small 3.1 24B / cloudflare** through OpenRouter without fallback. Their required parameters were verified in the public endpoint catalog. This is not a successful paid smoke test. Local Qwen2.5 1.5B Q4_K_M remains a separate development option.

## Observed evidence

| Population | Actual outcome | Interpretation |
| --- | --- | --- |
| Historical frozen genuine model attempts | 43 attempts: 37 REVIEW, 6 ERROR; 0/43 complete checked deliveries | Original v3 model/verifier, not today's release quality |
| Historical authored controls | 27 inputs: 2 REPAIRED, 25 REVIEW | Controls, not genuine model failures |
| Independent accuracy, unsafe-risk reduction and useful delivery | Pending / N/A | No fabricated human labels or accuracy estimates |
| Engineering validation in this pass | 334 backend tests passed; 189 archived traces matched | Automated checks, not a model safety score |

[Exact historical study](docs/SCIENTIFIC-RESULTS.md) ? [Recorded example publication](public_examples/recorded-fee-v1.json) ? [Current verification receipt](evidence/final-submission/validation.json). Historical evidence, sealed inputs and original tests are preserved. No held-out outputs were used for tuning in this pass.

## Windows setup

Use Python 3.12, Node 22 and Chrome for browser tests.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm --prefix frontend ci
npm --prefix frontend run build
.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/demo for the archived read-only flow. Configure an actual local model or server-side OpenRouter credentials to generate new answers; offline recordings do not become live results. Never put credentials in a VITE variable or enter citizen identifiers. [Local model setup](docs/JURY-QUICKSTART.md) ? [Public Render configuration](docs/PUBLIC-DEMO-DEPLOY.md).

## Verification

```powershell
.venv\Scripts\python.exe -m pytest tests -q
.venv\Scripts\python.exe -m scripts.replay_all tmp/submission-replay.json
cd frontend
npm run build
$env:CRASH_E2E_FIXTURES='1'
npx playwright test
Remove-Item Env:CRASH_E2E_FIXTURES
npx playwright test --config playwright.public.config.ts
npx playwright test --config playwright.jury.config.ts
```

HTTPS browser suites need temporary local certificates as described in the [deployment runbook](docs/PUBLIC-DEMO-DEPLOY.md). Fixtures and recordings are labeled and never counted as live inference. Public browsers have separate capability sessions, scoped idempotency/history/exports and CSRF. Operator endpoints remain protected or disabled. The public demo accepts synthetic examples only.

## Scope and limitations

Only approved Udyam preparation rules are verified. No eligibility decision, automatic registration, OTP/identifier collection or government affiliation. English verification is bounded; Hindi/Hinglish companion support remains provisional and REVIEW without independent validation. The oracle models starting routes under explicit assumptions, not actual office availability, fees, hours or completed registration. Official source drift, unresolved claims and operational failures fail closed.

Render Free can discard local history, sessions, idempotency and counters. The independently enforced, positive **non-resetting OpenRouter key cap** is mandatory before public paid requests. Provider credits and availability are separate requirements. No new paid model test was performed in this pass. Scaling requires durable storage, distributed limits and a separate authentication/security review. Independent safety, usefulness and accessibility effects remain unmeasured; completing annotations is not required to submit this prototype.

[Submission checklist](submission/GHCI-Round2/CHECKLIST.md) ? [Narrated video script](submission/GHCI-Round2/VIDEO-SCRIPT.md) ? [Decisions](docs/DECISIONS.md) ? [Progress](PROGRESS.md) ? [Previous README snapshot](docs/README-PRE-SUBMISSION.md).
