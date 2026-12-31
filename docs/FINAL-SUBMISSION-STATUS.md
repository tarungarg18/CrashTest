# Final release status and minimal operator actions

**Owner decision:** The owner has elected to keep the existing key unlimited. That key is unchanged. Under the explicitly retained public spending safeguards, paid public AI therefore remains disabled and no paid smoke is run. The recorded public flow is live and the submission does not require changing the key. Optionally use a separate capped demo key later while retaining the existing unlimited key for other uses.

**Latest observation:** Render now reports code/artifact commit `a9852aeeff577ac78fa37751902d7cc4880f4930` and the expected backend fingerprint. `/api/demo/recorded-fee` returns HTTP200 JSON, and anonymous GitHub access returns HTTP200. The current diagnostic is **KEY_UNLIMITED**, confirming that the configured key has no independent limit. The coding agent did not change Render settings or trigger a dashboard deployment; the deployment trigger is unknown. Set a positive OpenRouter per-key limit no greater than the configured app ceiling, reset Never, then retry status and confirm credits. No code redeploy is needed to expose this already-live feature. A later documentation/media-only handoff commit is optional for Render. See evidence/final-submission/deployed-after-readonly.json.

The sections below preserve the initial investigation and explain the rollout. Statements that the deployed cause/commit were unconfirmed describe the earlier observation, superseded by the update above. The earlier HTTP402 remains unexplained; an unlimited key does not by itself establish its credit-related cause.

The public site was directly observed at https://crashtest-ai-4qfc.onrender.com/: root and health returned HTTP200; public mode, the 235B target and Mistral extractor are configured. Status said "Unable to verify independent provider spending cap; AI requests are disabled." No current cloud success is claimed. GitHub's repository API reports public visibility. Render deployment records were unavailable through connected tools/GitHub deployments, and no Render credential is configured locally.

## What was diagnosed

The **implementation** collapsed distinct failures into that same message: metadata request/network failures, invalid JSON, missing fields and Decimal conversion failures. In particular an unlimited key has `limit:null`; the former `Decimal(str(None))` raised InvalidOperation and concealed that reason. Development regressions now distinguish unlimited, resetting, zero/exhausted, oversized, malformed and valid caps, plus HTTP401/402/403/429, network errors and timeouts. This identifies a real diagnostic defect, **not the account-specific cause of the deployed failure**. The exact deployed cause remains unconfirmed without its redacted metadata.

No safeguard was bypassed. The key must still have a positive finite non-resetting independent limit, remaining allowance, and a total limit no greater than JURY_SPEND_CAP_USD. Unsupported metadata fails closed. The current official /key schema includes limit, limit_remaining and limit_reset. Both pinned model catalog routes still advertise max_tokens, temperature and structured_outputs. [Observed catalog](../evidence/final-submission/provider-catalog.json). This metadata does not prove available account credits or successful inference.

## Minimal actions to restore AI

1. Deploy the verified final **main** commit from the handoff. Auto deploy is off, so Render needs a manual redeploy. Keep Docker, public mode, exact HTTPS PUBLIC_ORIGIN, absolute `/var/data/crashtest.sqlite`, and one instance/worker. Do not silently switch providers or model routes. The code's `/api/status` now includes a safe `releaseCommit` from Render's RENDER_GIT_COMMIT and the backend fingerprint, so the actual deployed revision can be checked after redeploy. Branch, instance count and database environment were inspected in repository configuration, not confirmed in the inaccessible Render dashboard.
2. Visit the app and choose **Retry status**. The new safe code and operator action identify the blocked stage. If the key is unlimited/resetting/over the ceiling, edit that key in OpenRouter: set a positive limit of **USD5 or less** (or your lower approved cap) and reset **Never**. Keep JURY_SPEND_CAP_USD=5, daily cap=1 and run cap=.25 as configured unless explicitly approving a different policy. Check available account credits separately. Do not paste any key into chat, screenshots, the frontend or Git. If a secret must change, set it only in Render and redeploy.

The image now includes this optional read-only diagnostic for an operator environment or Render Shell **where available**:

```text
python -m backend.readiness
```

Render Free may not offer Shell. The public UI's new code/action needs no Shell or secret disclosure. Network/timeout codes require checking outbound access to `https://openrouter.ai/api/v1/key`; invalid-key codes require replacing the revoked/invalid secret; schema errors require checking supported numeric fields. Do not bypass the check. The diagnostic prints only allowlisted fields and safe classifications, never key labels, headers, raw errors or keys. It makes zero inference calls. `/key` does not provide total account credits.

Only after both valid cap and credits are confirmed may at most one small synthetic smoke be attempted within the existing USD.25 run and USD1 per-instance daily limits. This pass had no configured inference key and no such confirmation, so **zero paid calls** were made and this smoke remains untested. Current model compatibility and the safe 402/429/timeout/malformed/source-unavailable paths were tested with catalog metadata and authored transports, not paid inference.

## Judge flow when AI remains unavailable

After redeploy, open `/demo`. It serves exactly one approved sanitized derivative of already-public artifacts. It never queries a shared database. Show original local-model reply, exact fee conflict, official reviewed excerpt, REVIEW/PARTIAL decision and INCONCLUSIVE whole-route trace. The offline recheck uses authored observations of reviewed excerpts and says so. It is not a fresh source fetch, cloud request, human quality annotation or successful whole-answer repair. Fresh visitor history can correctly be empty; other visitors' artifacts remain inaccessible.

Benchmarks prefer genuine historical model cohorts over offline rechecks. Authored controls and recordings remain separate, all human metrics remain pending where labels are absent, and no current-release accuracy claim is inferred from historical studies. No manual annotation task is required for submission.

The presentation and video use actual browser captures. The video explicitly distinguishes the observed public deployment from the locally running release and uses Windows synthetic narration, with no music. File checks, exact verification and any remaining deployment limitation are in the submission checklist and validation receipts.

Sources: [OpenRouter limits/schema](https://openrouter.ai/docs/api_reference/limits), [Render runtime commit variables](https://render.com/docs/environment-variables), [Render Free storage limits](https://render.com/docs/free). The paid lifetime cap is enforced independently by OpenRouter; Free instance storage/counters/history may disappear and no durable local guarantee is claimed.

The current catalog implies a conservative USD0.272125440 maximum reservation for six experiment calls, above the configured USD0.25 ceiling. The public default is now three calls (USD0.136062720 reservation); the six-call maximum remains subject to the same cost preflight. These are estimates/reservations, not charges. See evidence/final-submission/experiment-reservations.json. Public manual source refresh is visibly operator-only, matching the protected endpoint.
