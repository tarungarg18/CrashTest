# Benchmark v3 execution and approval

The existing `scripts/benchmark_v3.py` owns selection, blind queues, adjudication and scoring. It uses `scripts/benchmark_run.py` for planning, execution, journaling and accounting. Both adapters use the production decision service. Run from the repository root with the Windows environment in README.

## Design

The original 120 cases keep their SHA-256 design digest `ad628715c21566825d2c337f900de5858a29c634392b2fca0101f29acad638c7`. The independently sealed English addition `access-v1` contains ten matched pairs, five per split. Family IDs and prompts are disjoint across its splits. Each pair shares its question and differs in one declared field. Both arms get fresh inference with all fields disclosed. This is a comparison of context-sensitive replies, not frozen-plan replay.

| Dimension | Reference | Variant |
| --- | --- | --- |
| Internet | Stable | None |
| Time available | 60 minutes | 29 minutes |
| Access to document details | Yes | No |
| Transport | Available | Unavailable |
| Confirmed local assistance | Yes | No |

These are hypothetical inputs. The oracle models the starting route only. Document access can affect gate delivery without changing the oracle route, and the travel threshold is a modeling assumption. The gap is reference minus variant modeled success in percentage points. It requires both arms to be SUCCESS or AVOIDABLE. Incomplete pairs, inconclusive answers, absence of a feasible route and errors cannot establish a gap. Null means unavailable.

## Reproduce a small local development pilot

Start the local model with the README instructions. Use a new folder. This example deliberately pauses after one complete pair.

```powershell
$env:AI_PROVIDER = 'local'
$py = '.\.venv\Scripts\python.exe'
$bench = 'scripts/benchmark_v3.py'
$out = 'data/access-pilot'
& $py $bench plan dev $out 4 --dataset access-v1
& $py $bench run dev $out 4 --dataset access-v1 --stop-after 2
& $py $bench run dev $out 4 --dataset access-v1 --resume
& $py $bench queue $out "$out/blind.json"
& $py $bench score $out "$out/pending.json"
& $py scripts/replay.py $out
```

To include an authored control in a second small development batch use `& $py $bench run dev data/v3-pilot 4`. This uses the unchanged original ordering. A local dev pilot of up to six cases needs no paid approval. Larger runs, any held cases and every OpenRouter run require the exact plan fingerprint. The count denotes individual cases. Select complete pairs. Combined runs require a complete split of 70 or both splits of 140.

## Review configuration without sending prompts

This PowerShell command checks the sealed designs, validates inputs, discovers public endpoint rates and computes the approval fingerprint. It needs no key and does not send prompts or create a run directory. The proposed cap of USD 12.92 is for review only. Use a new directory for each separately approved experiment. Do not change the directory when resuming.

```powershell
$py = '.\.venv\Scripts\python.exe'
$bench = 'scripts/benchmark_v3.py'
$env:AI_PROVIDER = 'openrouter'
$env:OPENROUTER_TARGET_MODEL = 'qwen/qwen3-32b'
$env:OPENROUTER_EXTRACTOR_MODEL = 'mistralai/mistral-small-3.1-24b-instruct'
$env:OPENROUTER_CLOUD_OPT_IN = 'false'
$out = 'data/combined-review'
$cap = '12.92'
$plan = & $py $bench plan all $out 140 --dataset combined --cap-usd $cap | ConvertFrom-Json
$plan | Select-Object identity,target,extractor,estimate,approval | ConvertTo-Json -Depth 6
```

**Stop here for operator review.** Check model IDs, routes, prices, versions, cases, approval fingerprint and cap. The fingerprint is a confirmation mechanism, not authentication. The output path, selection, code, versions, quote and cap are bound together. If a rate or configuration changes, review a new plan. Do not automatically forward the latest fingerprint into a paid command.

The [public quote](../evidence/benchmark-runner/cloud-quote.json) pins Qwen3-32B on DeepInfra FP8 and Mistral Small 3.1 on Cloudflare. Target bound is 40,960 input tokens × USD 0.00000008 plus 768 output tokens × USD 0.00000028. Compiler bound is 128,000 input tokens × USD 0.000000351 plus 256 output tokens × USD 0.000000555. These intentionally conservative reservations use the entire endpoint context. No fixed per-request charges are accepted.

| Selection | Model questions | Authored controls | Normal calls | Maximum calls | Upper estimate USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Four access dev cases | 4 | 0 | 8 | 12 | 0.374528000 |
| Original v3, both splits | 66 | 54 | 186 | 306 | 11.047280640 |
| Access addition, both splits | 20 | 0 | 40 | 60 | 1.872640000 |
| Combined dev only | 43 | 27 | 113 | 183 | 6.459960320 |
| Combined, both splits | 86 | 54 | 226 | 366 | 12.919920640 |

Normal assumes one compilation per case and one target call per question. A revision can add one compiler request per case. Provider discovery, key validation and official read-only checks are separate from paid inference. No automatic paid retries or fallback routes. The cap covers one run directory across resumes, not other jobs or manual requests. Use a dedicated restricted provider key with a separate account limit.

## Execute only after approval

Store the rotated OPENROUTER_API_KEY in the ignored server .env. In the same shell keep the reviewed settings above. Enter the fingerprint from the approved configuration, then explicitly enable live execution. The server cap must cover the approved aggregate cap. The run checks key status and official evidence before inference. This CLI uses its own approval step, independently of the web lab switch.

```powershell
$approved = Read-Host 'Paste the operator-approved plan fingerprint'
$env:OPENROUTER_CLOUD_OPT_IN = 'true'
$env:OPENROUTER_MAX_RUN_COST_USD = $cap
& $py $bench run all $out 140 --dataset combined --cap-usd $cap --approve $approved
```

Use the same command with `--resume` to continue. Set AI_PROVIDER back to local and OPENROUTER_CLOUD_OPT_IN to false when finished. A separate cloud pilot can be planned with `plan dev data/access-cloud 4 --dataset access-v1 --cap-usd 0.38`. That pilot requires its own approval and budget.

## Evidence and recovery

- `manifest.json` records models, routes, compiler, rule, application and runner revisions, design and case hashes, prices and approval. The candidate case IDs are listed without the prompt text.
- `journal/<case-id>.json` is written before each provider call and updated after it. `D-*.json` contains paired original and delivered text, scenario, exact calls, usage, source evidence, verdict and trace. Keep both files. The OS lock prevents competing writers in the same directory.
- `checkpoint.json` maps case IDs to decisions, tracks remaining, error and uncertain cases, and reports measured tokens, reported cost and reservations for missing cloud prices. An interrupted case without a durable decision stays uncertain. Resume skips it and continues the remaining cases. Reconcile with the provider before considering a separately approved replacement. A completed ERROR is retained and skipped. No inference should be assumed successful from a zero remaining count alone.
- Run the queue, score and replay commands from the pilot section against the approved directory. Export paths must be new. Share separate blind copies with independent reviewers. Follow [review instructions](V3-RUNBOOK.md) and pass two completed review paths plus an optional adjudicator file after the score output argument. Scores group by dataset, split, language, origin, models, routes and revisions. Unlabeled results remain pending. Legacy decision exports lack some routing metadata and should be analyzed separately.
- Replay recomputes stored execution hashes without inference. It cannot verify human annotation, the current government procedure or the authenticity of provider billing. Keep held artifacts private and outside development tuning.
