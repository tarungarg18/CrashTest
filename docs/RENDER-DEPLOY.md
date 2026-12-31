# Deploy the protected jury workspace on Render

**Historical private-jury instructions. For the current login-free public release on main, follow [PUBLIC-DEMO-DEPLOY.md](PUBLIC-DEMO-DEPLOY.md). Do not apply the shared-workspace access or persistent-disk claims below to Render Free.**

This release uses one Docker service, FastAPI and built React at the same origin, with one worker/instance and SQLite on a persistent disk. It is a shared jury workspace: every signed-in reviewer and integration client can access all records in that workspace. It is not a multi-tenant public application. Use synthetic, non-sensitive data. Do not import your private local database or sealed evaluation inputs.

## Verification limits

Observed release CI: [clean container run for implementation 8de6a82](https://github.com/tarungarg18/CrashTest/actions/runs/52806498587). It was queued without a runner at handoff, not a passing build. Check the current result and any subsequent release-branch run before deploying. The committed deployment-status.json records the handoff state; application tests and schema validation passed independently of that pending container check.

Read the observed outcomes in evidence/render-release/validation.json. Docker is not installed on the development Windows host; no local Docker build/run is claimed. The release-container GitHub workflow builds the real image and performs health, access-control, aggregate-report, restart and missing-secret smoke tests without inference. Check its result for the exact pushed commit before deploying. No Render service has been created by Codex. No paid OpenRouter request was authorized or executed in this release task; catalog checks are public metadata, not authenticated inference. Supply a newly rotated key and validate actual inference after deployment within your chosen caps.

## Shortest dashboard sequence

1. At OpenRouter, create a **new restricted key**, with a provider-side spending limit of **USD 5** or your lower chosen amount. Do not reuse a key pasted into chat. Store it only in Render's runtime environment.
2. Render Dashboard → **New → Web Service** → connect `tarungarg18/CrashTest` → select **release/render-jury**.
3. Set **Language: Docker**, **Root Directory: blank (repository root)**, **Dockerfile Path: ./Dockerfile**, **Docker Command: blank (use image CMD)**, **Health Check Path: /healthz**, **Instances: 1**, **Auto Deploy: Off**. The multi-stage Dockerfile runs `npm ci`, the production React build and pinned Python installation. Do not enter a separate dashboard build/start command.
4. Choose a paid compute plan supporting a disk (Blueprint: **starter**). Add a **1 GB persistent disk at /var/data**. Use exactly `DATABASE=/var/data/crashtest.sqlite`; jobs, sessions and spending reservations use this same database. Paid inference refuses to run if its database directory is not a mounted filesystem.
5. Set the environment below. Replace the service URL and secret placeholders. Generate the jury code and integration secret independently with a password manager or `python -c "import secrets; print(secrets.token_urlsafe(32))"` run separately for each. Never copy them into Git or browser source.
6. Deploy the selected verified commit. Visit HTTPS `/healthz`, then the application; enter the jury access code in the sign-in page. Share that code privately. The separate integration secret is only for external API clients, not the browser UI.

| Environment variable | Value |
| --- | --- |
| DEPLOYMENT_MODE | jury |
| AI_PROVIDER | openrouter |
| PUBLIC_ORIGIN | https://YOUR-SERVICE.onrender.com (exact origin, no path) |
| DATABASE | /var/data/crashtest.sqlite |
| JURY_ACCESS_CODE | SECRET: independent random value, at least 24 characters |
| GATE_KEY | SECRET: different random integration secret, at least 32 characters |
| OPENROUTER_API_KEY | SECRET: newly rotated, restricted OpenRouter key |
| OPENROUTER_CLOUD_OPT_IN | true |
| OPENROUTER_TARGET_MODEL | qwen/qwen3-235b-a22b-2507 |
| OPENROUTER_EXTRACTOR_MODEL | mistralai/mistral-small-3.1-24b-instruct |
| OPENROUTER_MAX_RUN_COST_USD | 0.25 |
| JURY_SPEND_CAP_USD | 5.00 |
| JURY_DAILY_CAP_USD | 1.00 |
| OPENROUTER_ALLOW_LAB | true |
| MAX_CALLS | 12 |
| MODEL_TIMEOUT | 90 |
| SOURCE_TTL_HOURS | 24 |
| RATE_GENERATE | 6 |
| RATE_EXPERIMENT | 1 |

Render provides PORT; the command is `python -m uvicorn backend.api:app --host 0.0.0.0 --port "$PORT" --workers 1`. Container startup grants ownership of the dedicated disk directory and drops to UID/GID 10001 before running the application. Do not add another worker, instance or auto-scaler with this SQLite/process admission design. For a custom domain, change PUBLIC_ORIGIN before using it; the configured hostname is allowlisted and browser mutations require that exact origin.

The target is pinned in backend/router.py to **deepinfra/fp8**; the extractor to **cloudflare**. No separate route env variable exists and no automatic fallback is permitted. Public metadata observed during this task reported target pricing USD 0.09 input / 0.55 output per million tokens, and extractor USD 0.351 / 0.555. Prices and availability can change; the adapter rechecks required parameters/rates and pins per-call maximum prices. See evidence/render-release/provider-catalog.json. Schema support advertised in a catalog does not guarantee successful authenticated execution.

Target output is bounded to 768 tokens and extraction to 256, temperature 0. Worst-case full-context reservations at the observed catalog rates are approximately USD 0.114156 for one target plus two extraction calls. The USD 0.25 cap covers the existing bounded request or lab run; it is not a bill estimate. The durable lifetime and UTC-day caps apply across all requests and sessions. Missing/invalid reported cost holds the entire reservation, including after restart or key rotation. There is no automatic retry or reservation reset. A dedicated provider-side key cap remains necessary. Changing these environment limits is an operator spending decision, not authorization for Codex to run an experiment.

## Verify the public URL before sharing it

Production disables Uvicorn's raw URL access log (`--no-access-log`); the existing redacted operational logger records status/category/timing without query strings, prompts or credentials.

These access checks perform no inference:

```powershell
$base='https://YOUR-SERVICE.onrender.com'
curl.exe -i "$base/healthz"
curl.exe -i "$base/api/history"
curl.exe -i -H 'Content-Type: application/json' --data '{}' "$base/v1/assistant/respond"
```

Expect minimal HTTP 200 health and HTTP 401 for both anonymous data/inference calls. HTML deep links redirect to sign-in; they never reveal history. After signing in, test `/`, `/live`, `/overview`, `/failures`, `/benchmarks` and a saved decision link; verify static assets, keyboard navigation, mobile wrapping and sign-out. Cookie: `__Host-crashtest`, Secure, HttpOnly, SameSite=Strict, twelve-hour server-side expiry. Browser mutations require session CSRF and the configured origin. All accounts intentionally share this one jury workspace; there is no per-user privacy promise.

Then deliberately perform a small **operator-approved** paid smoke using the new key and configured limits: ask “how to start udyam registration”, English, stable internet. Inspect the actual original response, rule/source evidence, delivery status, stages and actual provider metadata. REVIEW with a clearly limited answer is valid; do not expect or force PASS. Recheck an authored fee control separately; it must be labeled authored. Try the offline profile and a wrong-service question; no disconnected portal recommendation or unrelated full approval is acceptable. Download/copy must agree with the delivered API contract.

External clients send `X-Gate-Key: YOUR_INTEGRATION_SECRET` on protected requests. Browser sessions never receive that secret or the provider key. Source refresh, jobs, history, exports, replay, experiments, OpenAPI and health detail routes are protected. Only minimal health, sign-in/session bootstrap and public static assets are anonymous. The anonymous session endpoint exposes no CSRF token or workspace history.

Use a small lab budget (for example two profiles, six attempts), inspect actual evaluated profiles/stop reason, then replay its stored trace. Rate limiting and cost exhaustion must return explicit failures; they are not accessibility/model errors. Stop when the intended quota is exhausted. Do not run any sealed study or old frozen command against this changed verifier.

## Persistence, restart and rollback

Synchronous advice requests also commit an inference-intent marker before possible paid work. If the process dies before saving a decision, an identical retry returns HTTP 409 for reconciliation instead of billing again. Capacity is checked before that marker, so a busy request that never started can safely retry. Successfully stored decisions, including operational ERROR decisions, are returned idempotently without regeneration.

Record a synthetic decision ID, restart the service, sign in and confirm it remains available. Restart during a synthetic job/run only when willing to consume its authorized reservation: unfinished jobs and runs become interrupted; no paid call is silently retried. Reconcile any uncertain call and provider charge before explicitly starting another request. Successful idempotent retries return the saved decision. Keep the disk and its database/WAL together; use a consistent SQLite backup or stopped-service copy, not a live single-file copy.

SQLite migrations add tables/indexes; old artifacts are not rewritten. Sessions, budgets and jobs live in the same persistent database. Rotating JURY_ACCESS_CODE invalidates existing sessions; rotating GATE_KEY changes integration access without clearing spending. Never delete the spend table/database to bypass exhausted limits. Back up before rolling back code. Old pre-auth branches are not a safe public rollback target: stop public access first, then choose a previously validated protected release or fix forward. Preserve the disk and approved caps.

Free Render preview has an ephemeral filesystem and spins down. It is suitable only for protected UI/aggregate inspection: without a mounted persistent database directory, paid inference is blocked. Use a paid persistent service for the functional jury demonstration. No local model is downloaded or launched in the container. Local development keeps AI_PROVIDER=local and DEPLOYMENT_MODE=local.

## Reproduce checks locally or in CI

```powershell
.venv/Scripts/python.exe -m pytest tests -q
npm --prefix frontend ci
npm --prefix frontend run build
$env:CRASH_E2E_FIXTURES='1'
npm --prefix frontend test
```

For HTTPS jury browser fixtures, generate a short-lived self-signed certificate at tmp/jury-key.pem and tmp/jury-cert.pem, then run `npx playwright test -c playwright.jury.config.ts` from frontend. The dedicated executable uses labeled authored providers/sources and never makes paid calls. Production has no fixture configuration switch. On a Docker-enabled machine run `docker build --pull -t crashtest-release .`; use the GitHub workflow's exact non-inference runtime smoke for a clean mounted container. Do not claim this command passed on a host without Docker.

References checked: [Render Docker](https://render.com/docs/docker), [persistent disks](https://render.com/docs/disks), [Blueprint schema](https://render.com/docs/blueprint-spec), [OpenRouter provider routing](https://openrouter.ai/docs/guides/routing/provider-selection), [credit and rate limits](https://openrouter.ai/docs/api_reference/limits). Deployment success, authenticated cloud behavior and jury usefulness are separate from these code and fixture checks.
