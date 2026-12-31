# Login-free public demo on Render

The current `main` release replaces the public jury login with an invisible one-hour browser capability cookie. No access code or sign-out UI appears in public mode. Only synthetic example questions and server-authored controls are accepted. Existing shared records are operator-only; new records belong to the visitor who created them. This is a bounded demonstration, not a general service for personal information.

## Deploy the new branch

1. In the existing Render service, change **Branch from release/render-jury to main**. Use Docker, repository root, `./Dockerfile`, the image's default command, `/healthz`, one worker/instance and **Auto Deploy Off**. Manually deploy the verified main commit reported at handoff. Git push alone does not redeploy with this configuration.
2. Set `DEPLOYMENT_MODE=public`, `AI_PROVIDER=openrouter`, `DATABASE=/var/data/crashtest.sqlite`, and `PUBLIC_ORIGIN=https://YOUR-SERVICE.onrender.com` (exact external HTTPS origin, no path). Remove `JURY_ACCESS_CODE`. Leave `GATE_KEY` empty to disable privileged integrations, or configure an independent random secret of at least 32 characters for operator clients only. Never enter either server key in the website or a `VITE_` variable.
3. In OpenRouter's dashboard create/configure a restricted inference key with a **non-resetting total limit of USD 5 or lower**. A zero, unlimited, exhausted, resetting or unverifiable cap blocks public inference. The cap must be no greater than `JURY_SPEND_CAP_USD`. Set that key only as Render's secret `OPENROUTER_API_KEY`. The app reads `/api/v1/key` before paid calls; it does not have permission to set the provider limit. Configuring that independent cap is an operator prerequisite. Use a rotated key.
4. Set these explicit values (also in `render.yaml`):

```dotenv
OPENROUTER_TARGET_MODEL=qwen/qwen3-235b-a22b-2507
OPENROUTER_EXTRACTOR_MODEL=mistralai/mistral-small-3.1-24b-instruct
OPENROUTER_CLOUD_OPT_IN=true
OPENROUTER_MAX_RUN_COST_USD=0.25
JURY_SPEND_CAP_USD=5.00
JURY_DAILY_CAP_USD=1.00
OPENROUTER_ALLOW_LAB=true
MAX_CALLS=6
MODEL_TIMEOUT=90
RATE_GENERATE=2
RATE_EXPERIMENT=1
```

5. For **Render Free**, remove the existing persistent disk before changing the instance plan to Free; export anything you must retain privately first. Do not import a local/shared database into the public service. Alternatively retain paid compute/disk, with the same public isolation. The Blueprint now specifies Free without a disk; changing a YAML file does not automatically migrate an existing manually configured service.
6. Confirm anonymous `/` and `/live` load without a login. The intended flow selects a synthetic question and constraints, checks actual configured model output, and downloads its checklist. In a second private browser, the first visitor's decision/export URL must return 404. Privileged `/api/health`, `/sources/refresh`, `/v1/advice/check`, `/v1/assistant/respond`, raw-text jobs and case repair/minimize/regress are not public. Public assistant traffic uses `/v1/jobs/respond` plus CSRF. Do not place a gate key in browser tools to bypass these protections.

## Limits and storage

Each temporary browser session has at most **five AI/control attempts and one experiment**, bounded to **two profiles, six calls, one trial**. Duplicate request IDs within that visitor return their existing work, without consuming another attempt. Different visitors have separate request namespaces. The server also applies per-peer, per-session and global per-minute controls; inference admission is two jobs, one experiment, and the provider adapter permits one active inference call. Bodies are limited to 18,000 bytes plus stricter Pydantic field bounds. No automatic provider/model fallback or paid retry occurs.

The SQLite ledger reserves worst-case call cost before sending paid work, retaining full reservations for uncertain costs. Daily USD 1 and lifetime USD 5 apply **only while that database survives**. Environment names `JURY_*` remain for compatibility; in public Free mode they are not durable account limits. Browser cookies can be cleared, proxy peer addresses may be shared, and sessions are not verified identities. These controls reduce abuse but cannot guarantee a total spend across database loss. The independently enforced OpenRouter key limit is the final spending safeguard.

Render Free can spin down after inactivity and lose local files on restart, redeploy or spin-down. History, ownership/session rows, idempotency markers, spending ledger and in-memory rate counters can all reset. No restart-persistent history or quota is promised. Lost capabilities cannot read previous records. A restored database must retain its ownership table; unowned records remain private. Browser-local checklist progress may remain on the same device. See [Render Free documentation](https://render.com/docs/free).

## Investigating HTTP 402 safely

This workspace had no selected-provider OpenRouter key or Render credentials during this change. No account-specific cause or successful paid deployment smoke check is claimed. Transport tests reproduce 402 without a paid request, and the citizen app displays that credits/provider allowance are unavailable rather than unchecked advice.

On a machine with the Render runtime environment configured, run this **read-only, zero-inference** diagnostic:

```powershell
$env:AI_PROVIDER='openrouter'
.venv\Scripts\python.exe -m scripts.openrouter_diagnostic
```

In Render Shell use `python -m scripts.openrouter_diagnostic` only if the scripts are installed separately; the minimal production image deliberately excludes development scripts. From an operator workstation configure the same secret locally instead. The diagnostic prints only HTTP status and allowlisted key-budget fields, never the key, raw error payload, key label or authorization headers. `/key` does **not** report total account credit balance. Check the OpenRouter dashboard for account credits, key remaining limit, and in-flight spending. HTTP 403 may indicate permissions or budget; 429 is rate limiting. See [OpenRouter limits](https://openrouter.ai/docs/api_reference/limits). Do not share raw environment dumps or request headers.

## Reproduce verification without paid inference

```powershell
.venv\Scripts\python.exe -m pytest tests -q
cd frontend
npm ci
npm run build
npx playwright test --config playwright.public.config.ts
$env:CRASH_E2E_FIXTURES='1'
npx playwright test
Remove-Item Env:CRASH_E2E_FIXTURES
npx playwright test --config playwright.jury.config.ts
cd ..
.venv\Scripts\python.exe -m scripts.replay_all tmp/public-replay.json
```

Public and historical jury browser fixtures require ignored `tmp/jury-key.pem` and `tmp/jury-cert.pem` for loopback HTTPS. Generate a temporary test certificate locally (never commit a private key): `openssl req -x509 -newkey rsa:2048 -nodes -keyout tmp/jury-key.pem -out tmp/jury-cert.pem -days 2 -subj /CN=127.0.0.1`. Browser transports and authored fixtures are explicitly labeled, not presented as live model evidence. Do not rebuild frontend assets while browser tests are using them. The GitHub container workflow covers both modes without provider calls; local Docker verification remains unavailable if Docker is not installed.

No paid model tests or held-out inference were performed for this task. Backend/application revision changed, so older frozen execution fingerprints do not authorize new studies; any new evaluation needs a new approved configuration and spending cap. Original evidence remains unchanged.
