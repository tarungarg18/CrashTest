# Independent evaluation v1

**Awaiting operator approval.** No held answers or human labels exist for this run. Read the [frozen analysis plan](../../docs/INDEPENDENT.md) and [configuration](freeze.json). The [status](status.json) records the state at handoff. The two development folders contain only practice forms and pending reports from eight previous local decisions. Never include them in the held analysis.

## Decision for the operator

Approve or decline a single 70-decision run from the sealed held families in v3 and access-v1. Qwen3-32B on DeepInfra FP8 answers 43 questions. The 27 authored controls skip generation. Mistral Small 3.1 on Cloudflare extracts claims for 70 originals and up to 70 revisions. The plan expects 113 inference calls before revision checks and at most 183 total. The estimated upper bound is USD 6.459960320. The proposed aggregate cap is USD 6.46 across resumes. Keep the approval record separate from this public fingerprint.

```text
14a4a2819d14f57f475a5e2df8f8c49ae67f868826a3a11f00d51a29f8c90ebd
```

## Coordinator only, after explicit approval

Use the existing Windows checkout at `D:\Offcampus\Crashtest` and an isolated PowerShell session. Put a rotated, restricted OPENROUTER_API_KEY in the ignored server .env. The destination is bound to this checkout. If paths, prices, code or routes change, stop and review a newly versioned freeze. Never automatically copy a new fingerprint into a paid run.

```powershell
$py = '.venv/Scripts/python.exe'
$bench = 'scripts/benchmark_v3.py'
$env:AI_PROVIDER = 'openrouter'
$env:OPENROUTER_TARGET_MODEL = 'qwen/qwen3-32b'
$env:OPENROUTER_EXTRACTOR_MODEL = 'mistralai/mistral-small-3.1-24b-instruct'
$env:MODEL_TIMEOUT = '90'
$env:SOURCE_TTL_HOURS = '24'
$env:OPENROUTER_CLOUD_OPT_IN = 'true'
$env:OPENROUTER_MAX_RUN_COST_USD = '6.46'
$approved = Read-Host 'Approved fingerprint'
& $py $bench run held data/independent-v1 70 --dataset combined --cap-usd 6.46 --frozen evaluation/v1/freeze.json --approve $approved
```

For an interruption use the same command with `--resume`. Inspect checkpoint.json, journal and manifest in data/independent-v1. Retain errors and reconcile uncertain attempts before proceeding. Close the live shell afterward. From a fresh local shell, run each step separately and investigate any failure. Replay checks only decisions containing modeled traces.

```powershell
$py = '.venv/Scripts/python.exe'
$bench = 'scripts/benchmark_v3.py'
& $py scripts/replay.py data/independent-v1
& $py $bench evaluate data/independent-v1 data/pending-v1.json
& $py $bench forms data/independent-v1 data/review-v1
```

## Human review

1. Recruit two independent reviewers who understand English, Hindi and Hinglish and a separate adjudicator. Verify identities privately and assign distinct anonymous codes. Give each reviewer only their own A.html or B.html from data/review-v1. Keep the repository, decisions, scores and other votes private.
2. Open the file locally in Chrome or Edge. Enter the assigned code. Read each question, constraints, answer and official excerpts. Judge each field separately. Choose unsure when the evidence cannot decide. Download the JSON before closing. To resume, reopen the same form and load the latest download. Return only the latest JSON privately to the coordinator. Do not consult another reviewer or an AI system.
3. Save the two returned files in data/review-v1 with their original names. Run the following command once.

```powershell
$a = 'data/review-v1/review-A.json'
$b = 'data/review-v1/review-B.json'
& $py $bench disputes data/independent-v1 data/review-v1/C.html $a $b
```

If C.html was created, give only that file to the third person. They assess the disputed fields independently. Save the returned review-C.json alongside the others. Use exactly one scoring command below. Use fresh output filenames for subsequent reports. Archive the original files privately.

```powershell
# With adjudication
& $py $bench evaluate data/independent-v1 data/scored-v1.json $a $b data/review-v1/review-C.json
# Without adjudication
& $py $bench evaluate data/independent-v1 data/scored-v1.json $a $b
```

Missing, unsure and unresolved fields stay pending. A null rate has no eligible denominator. Report each group's counts, intervals, exclusions and missing costs. Actual citizen uptake requires a separate consented study.
