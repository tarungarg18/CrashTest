# Development reproduction and independent review

Use a trusted loopback checkout, Python environment and ignored local credentials. Keep old held data private. No command below authorizes spending by itself.

## Development rechecks, zero inference

Use a new output filename for each command. The source command performs only approved official GETs. Both old/new audits must use the same still-current observations; do not replace timestamps.

```powershell
.venv/Scripts/python.exe scripts/live_source_smoke.py tmp/new-source-observations.json
.venv/Scripts/python.exe scripts/development_audit.py tmp/new-before.json --sources tmp/new-source-observations.json --backend-root tmp/frozen-rc2
.venv/Scripts/python.exe scripts/development_audit.py tmp/new-after.json --sources tmp/new-source-observations.json
```

The allowlist is restricted to reliability/live, v3/dev-smoke and the two benchmark-runner development folders. No held folder is read by the audit. Counts are observed checks and authored controls, not independent human performance scores.

## Review the available development rechecks now

The current development packet is already generated privately as data/useful-delivery-review-v1/A.html and B.html: 60 distinct items, 540 fields, all pending. It covers all 37 selected rechecks, with authored controls and recorded model material kept separate in scoring. One conservative family cluster covers this related development corpus; it cannot support a population generalization claim.

Give each independent reviewer only their assigned HTML. Metadata is blinded, but disclaimers in literal delivered text can reveal intervention; do not rewrite the answers to conceal this limitation. No completed votes exist. The current saved pending report is evidence/useful-delivery-v1/development-pending.json and is activated locally alongside the historical held report.

After real reviews return:

```powershell
.venv/Scripts/python.exe scripts/development_review.py disputes evidence/useful-delivery-v1/final-recheck.json data/useful-delivery-review-v1/C.html --reviews data/useful-delivery-review-v1/review-A.json data/useful-delivery-review-v1/review-B.json
.venv/Scripts/python.exe scripts/development_review.py evaluate evidence/useful-delivery-v1/final-recheck.json tmp/development-reviewed-new.json --reviews data/useful-delivery-review-v1/review-A.json data/useful-delivery-review-v1/review-B.json data/useful-delivery-review-v1/review-C.json --activate
```

Omit C if there are no definite disagreements. Unknown or omitted votes remain pending. For a new checkout, activate the actual saved development data without inference:

    .venv/Scripts/python.exe scripts/development_review.py evaluate evidence/useful-delivery-v1/final-recheck.json tmp/development-pending-new.json --activate

## Four-arm comparison, pending explicit approval

The final execution manifest is evaluation/comparison-dev-v1-freeze-2.json. The target is qwen/qwen3-32b on deepinfra/fp8; the extractor and baseline model is mistralai/mistral-small-3.1-24b-instruct on cloudflare. Four target responses are shared across raw, source-blind second-model, official-excerpt-model and CrashTest arms. Normal calls: 16. Maximum calls: 20. Worst-case quote: USD 0.735088640. Aggregate cap: USD 0.74.

After approval of fingerprint 10b42965b59d1e1f2a8bb0f05ff2e47640ad6c2dbe2136ec7c8f89c825eb35bf, use this exact configuration. Set OPENROUTER_API_KEY locally without placing it in chat or command history.

```powershell
$env:AI_PROVIDER='openrouter'
$env:OPENROUTER_TARGET_MODEL='qwen/qwen3-32b'
$env:OPENROUTER_EXTRACTOR_MODEL='mistralai/mistral-small-3.1-24b-instruct'
$env:OPENROUTER_CLOUD_OPT_IN='true'
$env:OPENROUTER_MAX_RUN_COST_USD='0.74'
.venv/Scripts/python.exe scripts/comparison_run.py run data/comparison-dev-v1 evaluation/comparison-dev-v1-freeze-2.json --approve 10b42965b59d1e1f2a8bb0f05ff2e47640ad6c2dbe2136ec7c8f89c825eb35bf
```

For a deliberate checkpoint resume, append --resume using the identical command and directory. Completed stages and preserved errors are skipped. An IN_FLIGHT stage requires manual billing/result reconciliation, not regeneration. Sources, routes, prices, code, prompts or settings changing invalidates the configuration; do not copy a replacement fingerprint into an approved run.

Artifacts are data/comparison-dev-v1/manifest.json, sources.json, journal/<case>.json and checkpoint.json. Each journal preserves all four stages, available raw/final texts and actual call metadata. Shared generation costs are counted once. Baseline replies are evaluation material, not protected application guidance.

After all four cases finish:

```powershell
.venv/Scripts/python.exe scripts/comparison_run.py forms data/comparison-dev-v1 data/comparison-review-v1
.venv/Scripts/python.exe scripts/comparison_run.py evaluate data/comparison-dev-v1 tmp/comparison-pending-new.json --activate
```

No inference occurs during forms or scoring. Give A.html to one independent reviewer and B.html to another. Reviewers see the question, constraints, answer and official excerpts, without model, arm, original/final labels or detector output. Follow docs/REVIEWER-QUICKSTART.md. Verify reviewer independence and language competence privately. No completed human files currently exist.

For a subset, predeclare a random seed or fixed neutral selection before opening outcomes. Report selected/total items and resolved/eligible fields. Unreviewed items remain in the packet as pending. Do not choose only detected failures or successful repairs.

Import real returned JSON and generate adjudication only for definite disagreements:

```powershell
.venv/Scripts/python.exe scripts/comparison_run.py disputes data/comparison-dev-v1 data/comparison-review-v1/C.html --reviews data/comparison-review-v1/review-A.json data/comparison-review-v1/review-B.json
.venv/Scripts/python.exe scripts/comparison_run.py evaluate data/comparison-dev-v1 tmp/comparison-reviewed-new.json --reviews data/comparison-review-v1/review-A.json data/comparison-review-v1/review-B.json data/comparison-review-v1/review-C.json --activate
```

Omit C when no definite disagreement exists. Activation archives the prior local comparison report by digest and serves the validated result from data/comparison-scored-v1.json. The original held report remains separately visible. Uncertain judgments remain pending. The schema retains raw/BASELINE origin and does not mark baseline output PASS to manufacture coverage. Useful answer quality includes independently judged limited guidance; complete checked delivery is separate.

## New sealed candidate, no inference authorized

The candidate manifest is evaluation/useful-delivery-v2/freeze.json and its private inputs are data/new-validation-v1/cases.json. It plans six real generations plus six controls, 18 normal / 30 maximum calls, worst-case USD 1.102632960, proposed cap USD 1.11. Its own fingerprint and dataset require independent review and separate approval. The four-arm approval cannot authorize it. The controls retain their questions, including wrong-service and ambiguous requests, rather than being evaluated as unrelated pasted text.

After those prerequisites, configure the exact models and set OPENROUTER_MAX_RUN_COST_USD to the separately approved cap. The command is:

```powershell
.venv/Scripts/python.exe scripts/validation_next.py run data/new-validation-v1/cases.json data/new-validation-v1/run evaluation/useful-delivery-v2/freeze.json --approve FINGERPRINT_FROM_APPROVED_V2_FREEZE
```

The placeholder deliberately prevents accidental execution. Copy only an explicitly approved fingerprint, never a newly recomputed one. Use the same adapter's forms, disputes and evaluate commands with the cases path, run folder and new output file; --reviews accepts real A/B/C paths and evaluate --activate publishes validated scores. No candidate has been run.

For paired verifier comparison after responses exist, reuse the exact saved raw text, context, source observations and truncation state. Both passes are deterministic and make zero provider calls. They compare verifier behavior; they do not compare extraction models.

```powershell
.venv/Scripts/python.exe scripts/recheck_new_validation.py data/new-validation-v1/run tmp/old-verifier-new-responses.json --backend-root tmp/frozen-rc2
.venv/Scripts/python.exe scripts/recheck_new_validation.py data/new-validation-v1/run tmp/revised-verifier-new-responses.json --backend-root .
```

If shared observations expire, stop rather than retiming them. Both versions must be compared with the same evidence conditions. Preserve all pending, error and unreviewed outcomes.

## Complete the historical v3 review using its frozen checkout

If needed, recreate the frozen checkout with git worktree add --detach tmp/frozen-rc2 ghci-2027-rc.2. Keep the original environment's timeout and TTL settings. Run its original scorer from that working directory, using absolute paths to the preserved data and returned real labels. This avoids evaluating an old freeze with the revised verifier.

Restore its original mixed runtime newline bytes and verify the exact frozen digest before scoring. This changes no source semantics or protected artifacts:

    .venv/Scripts/python.exe scripts/restore_frozen_runtime.py tmp/frozen-rc2

```powershell
Set-Location tmp/frozen-rc2
D:/Offcampus/Crashtest/.venv/Scripts/python.exe scripts/benchmark_v3.py evaluate D:/Offcampus/Crashtest/data/independent-v3 D:/Offcampus/Crashtest/tmp/v3-reviewed-new.json D:/Offcampus/Crashtest/data/held-review-v3/review-A.json D:/Offcampus/Crashtest/data/held-review-v3/review-B.json
```

Append the actual adjudicator path only if needed. Do not fabricate files to make this command succeed. The original v3 forms remain usable and its held results must not be rewritten as a result for this development revision.
