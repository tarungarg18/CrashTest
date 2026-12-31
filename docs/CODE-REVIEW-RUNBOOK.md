# Corrected revision: evaluation and jury runbook

No paid experiment below is authorized yet. Approval must name the exact fingerprint and aggregate ceiling. No secret belongs in command history or chat; configure OPENROUTER_API_KEY in the ignored local .env. A fresh source check must succeed before study execution. An unavailable route or changed price/configuration stops the runner; there is no provider fallback.

| Study | Fingerprint | Normal / maximum provider calls | Worst-case quote / proposed cap USD |
| --- | --- | --- | --- |
| Four-arm development comparison | 16f9fdf7a57bb652bedc0e0e35e4bae50c0dab40b9c26c5b3c4418ff71f61d61 | 16 / 20 | 0.735088640 / 0.74 |
| Shared-generation model-quality development study | 82c993a8c6cf8140cadbc9b1eee650ddf9a10af222c5c3bc3051a30a5517cf80 | 24 / 40 | 1.042176000 / 1.05 |
| Separately sealed candidate, external independence review pending | f1cd228963432751467e0d37b74d4c6f9ddbbbffb4bd79cf36b4bff3ac3e219d | 18 / 30 | 1.102632960 / 1.11 |

These are full-context worst-case reservations, not measured charges or expected bills. Unknown actual charges retain reservations. Public metadata GETs and authenticated preflight are additional network operations, not inference calls. No completed paid request is repeated automatically. Uncertain journal stages require billing/result reconciliation.

All studies retain temperature 0, 768 target output tokens and 256 extraction output tokens. The comparison/candidate use target qwen/qwen3-32b via deepinfra/fp8 and extractor mistralai/mistral-small-3.1-24b-instruct via cloudflare. The quality study adds target qwen/qwen3-235b-a22b-2507 via deepinfra/fp8 and extractor meta-llama/llama-3.3-70b-instruct via deepinfra/turbo, with each exact model pairing explicit. Routes require ZDR, denied data collection, required parameter support and no fallback.

## Execute only after separate approval

Run from the repository root in the frozen revision. Set only the cap for the separately approved study.

```powershell
$env:AI_PROVIDER='openrouter'
$env:OPENROUTER_TARGET_MODEL='qwen/qwen3-32b'
$env:OPENROUTER_EXTRACTOR_MODEL='mistralai/mistral-small-3.1-24b-instruct'
$env:OPENROUTER_CLOUD_OPT_IN='true'
$env:OPENROUTER_MAX_RUN_COST_USD='0.74'
.venv/Scripts/python.exe scripts/comparison_run.py run data/comparison-dev-v1 evaluation/code-review-v1/comparison-freeze.json --approve 16f9fdf7a57bb652bedc0e0e35e4bae50c0dab40b9c26c5b3c4418ff71f61d61
```

Only after separate quality-study approval, change the cap to 1.05 and execute:

```powershell
.venv/Scripts/python.exe scripts/model_quality_run.py run data/model-quality-dev-v1 evaluation/code-review-v1/model-quality-freeze.json --approve 82c993a8c6cf8140cadbc9b1eee650ddf9a10af222c5c3bc3051a30a5517cf80
```

Only after external candidate review and its separate approval, change the cap to 1.11 and execute:

```powershell
.venv/Scripts/python.exe scripts/validation_next.py run data/new-validation-v1/cases.json data/new-validation-run-v1 evaluation/code-review-v1/candidate-freeze.json --approve f1cd228963432751467e0d37b74d4c6f9ddbbbffb4bd79cf36b4bff3ac3e219d
```

Append --resume only for the identical study and directory. Completed successes and errors are skipped. Prices, source validity, models, routes, backend, scoring code or manifest changes invalidate execution. The candidate is private and is not distributed in a fresh checkout.

Artifacts: each run folder contains manifest.json, sources.json, journal/<case>.json and checkpoint.json. Journals retain actual raw/gate/baseline outputs and calls. Four-arm comparison stages preserve RAW/BASELINE semantics. Quality-study total accounting counts shared targets once, while group gate costs exclude shared generation and explicitly identify that allocation.

## Independent review and publication

```powershell
.venv/Scripts/python.exe scripts/comparison_run.py forms data/comparison-dev-v1 data/comparison-review-v1
.venv/Scripts/python.exe scripts/comparison_run.py evaluate data/comparison-dev-v1 tmp/comparison-pending-new.json --activate
.venv/Scripts/python.exe scripts/model_quality_run.py forms data/model-quality-dev-v1 data/model-quality-review-v1
.venv/Scripts/python.exe scripts/model_quality_run.py evaluate data/model-quality-dev-v1 tmp/model-quality-pending-new.json --activate
```

Run these only after their corresponding study completes. Give A.html and B.html to two distinct independent reviewers; each exports their real decisions. Follow docs/REVIEWER-QUICKSTART.md. Use the same runner's disputes command with --reviews A.json B.json to generate C for a separate adjudicator. Supply real returned A/B/C JSON to evaluate --reviews. Missing/uncertain labels stay pending. The quality semantic-span-sheet.json is a separate blank bilingual-independent semantic review task where relevant; no LLM or compiler output is human truth. This four-English-prompt study does not establish multilingual quality.

Reports publish separately to data/held-scored-v3.json, development-scored-v1.json, comparison-scored-v1.json, candidate-scored-v2.json and model-quality-scored-v1.json. Legacy paths are read by content without modifying frozen reports. Fresh checkouts load committed held/development aggregates without private databases or annotations.

For the current zero-inference development packet:

```powershell
.venv/Scripts/python.exe scripts/development_review.py disputes evidence/code-review-v1/development-recheck.json data/code-review-v1-review/C.html --reviews data/code-review-v1-review/review-A.json data/code-review-v1-review/review-B.json
.venv/Scripts/python.exe scripts/development_review.py evaluate evidence/code-review-v1/development-recheck.json tmp/code-review-human-results.json --reviews data/code-review-v1-review/review-A.json data/code-review-v1-review/review-B.json data/code-review-v1-review/review-C.json --activate
```

Omit C when no definite disagreements exist. Do not fill pending fields using the detector. The original held packet remains separate and requires its frozen rc.2 scorer.
