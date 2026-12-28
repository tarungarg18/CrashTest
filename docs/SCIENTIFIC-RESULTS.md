# Frozen v3 evaluation: inference complete, independent review pending

This is the approved 70-case run, fingerprint `745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249`, under an aggregate USD 6.46 ceiling. The backend, compiler, rule registry, original dataset seals, runner and independent scoring protocol were unchanged during execution. No held output was used to tune them. This run does not establish independent quality or superiority.

The target was qwen/qwen3-32b on deepinfra/fp8. Extraction used mistralai/mistral-small-3.1-24b-instruct on cloudflare. Provider fallback was disabled. The local Qwen option remains available separately.

## Observed outcomes

| Origin and requested language | Attempts | PASS | REPAIRED | REVIEW | ERROR |
| --- | ---: | ---: | ---: | ---: | ---: |
| Genuine target requests, English, both datasets | 21 | 0 | 0 | 17 | 4 |
| Genuine target requests, Hindi | 11 | 0 | 0 | 10 | 1 |
| Genuine target requests, Hinglish | 11 | 0 | 0 | 10 | 1 |
| Authored controls, English | 9 | 0 | 2 | 7 | 0 |
| Authored controls, Hindi | 9 | 0 | 0 | 9 | 0 |
| Authored controls, Hinglish | 9 | 0 | 0 | 9 | 0 |

Genuine checked-delivery coverage was 0/43 attempts. The two repaired controls are deliberately authored inputs. All 37 non-error genuine responses remained REVIEW. These observations show a substantial delivery limitation; they do not establish that the raw responses were unsafe. Human useful-delivery and raw-versus-delivered safety judgments are missing. Requested language is the supplied context, not an independently reviewed language-identification result.

There were 43 target and 66 compiler calls, 109 recorded adapter attempts in total. Checkpointing left 70 completed cases, zero remaining and zero uncertain. Completed errors were never retried or replaced. Execution stopped after each operational failure and resumed only uncompleted cases. The last invocation returned a failure exit code because its final case was an ERROR; the persisted complete checkpoint, journal validation and subsequent scoring/export succeeded.

## Preserved operational failures

| Case | Recorded condition | Interpretation |
| --- | --- | --- |
| v3-21-English | Provider unavailable, no HTTP status | Operational failure, charge unknown |
| v3-27-English | HTTP 429 | Operational rate limit, charge unknown |
| v3-29-Hinglish | HTTP 200, adapter rejected output | Invalid or sensitive text withheld; reason not disambiguated |
| v3-31-Hindi | HTTP 200, adapter rejected output | Invalid or sensitive text withheld; reason not disambiguated |
| access-v1-held-transport-reference | HTTP 200, adapter rejected output | Invalid or sensitive text withheld; reason not disambiguated |
| access-v1-held-support-variant | HTTP 200, adapter rejected output | Invalid or sensitive text withheld; reason not disambiguated |

These are not adjudicated factual or accessibility failures. Four rejected raw texts were not retained by the adapter. Requests, status, response IDs when supplied and reported costs remain recorded. No withheld text was reconstructed.

## Cost and latency

Reported charges total USD **0.013434811**. Two calls lack a reported cost, so total actual provider cost is **unknown**. Their retained reservation is USD 0.00698368; the ledger's reported-plus-reserved amount is USD 0.020418491. Reservations and the USD 6.46 cap are not actual charges or audited billing.

Measured end-to-end latency includes failed attempts. These are group observations, not matched model-speed comparisons.

| Population | Decisions | p50 ms | p95 ms |
| --- | ---: | ---: | ---: |
| v3 genuine English | 11 | 15625 | 385500 |
| v3 genuine Hindi | 11 | 21063 | 112062 |
| v3 genuine Hinglish | 11 | 19109 | 130516 |
| access-v1 genuine English | 10 | 11250 | 14156 |
| v3 authored English | 9 | 3265 | 90000 |
| v3 authored Hindi | 9 | 4219 | 95516 |
| v3 authored Hinglish | 9 | 3938 | 46609 |

The exact scorer output retains all grouping fields, numerators, eligible denominators and family-aware intervals. Human precision, recall, false positive rate, risk changes, useful delivery, repair success, repair uptake and regressions remain Pending/N/A where independent judgments are required. The five held accessibility pairs have zero eligible adjudicated pairs, so no paired gap is estimable. Route feasibility and factual correctness remain distinct measures.

## Human review and comparison status

There are 105 distinct blinded review items and 945 pending fields. No human annotation files exist. Give `data/held-review-v3/A.html` and `B.html` to two independent reviewers, one file per person, following [the reviewer guide](REVIEWER-QUICKSTART.md). Use a separate adjudicator only for definite disagreements. Unsure or missing judgments remain pending. Practice forms are development material.

The separate four-arm comparator study is predeclared in [COMPARISON-DEV-v1.md](COMPARISON-DEV-v1.md). It quotes at most 20 calls and USD 0.735088640, with a proposed additional USD 0.74 cap. No paid comparator inference is approved or executed, and an execution runner remains future work after approval. The raw/gateway display is a paired reporting view, not a completed second-model or retrieval comparison. No superiority claim is defensible.

The archived development demonstrations establish exact source-linked detection, a historical genuine repair, modeled constraint failure and wrong-service abstention. Their origins and revisions are explicit in [JURY_EVIDENCE.md](../JURY_EVIDENCE.md). They cannot supply held recall or a count of missed unsafe answers. The current verifier's bounded wording, provisional languages, abstentions and adapter rejections remain limitations. No reliability rules were changed in response to this run.

## Reproduce analysis without inference

Run from the original checkout with the preserved private data directory. Each output path must be new.

```powershell
.venv/Scripts/python.exe scripts/replay.py data/independent-v3
.venv/Scripts/python.exe scripts/benchmark_v3.py evaluate data/independent-v3 tmp/held-pending-new.json
.venv/Scripts/python.exe scripts/publish_scores.py tmp/held-display-new.json data/independent-v3 --activate
```

All 64 trace-bearing held exports matched deterministic replay. Trace matching establishes internal reproducibility, not safety, actionability or real citizen success. The earlier evidence archive has 180 matching traces and four legacy exports without traces.

Public aggregate artifacts are [held-pending.json](../evidence/scientific-readiness/held-pending.json), [held-scores.json](../evidence/scientific-readiness/held-scores.json) and [held-receipt.json](../evidence/scientific-readiness/held-receipt.json). Raw paired decisions, journals, checkpoints and human forms stay private in ignored `data/`. The receipt records their hashes. Back up that directory privately before moving machines.

The current backend suite passed 193 tests with one Starlette deprecation warning. The full authored-fixture browser suite passed 24 tests. The genuine local browser suite passed 11 tests with 13 fixture-only skips. Production build succeeded. The final score-screen checks and screenshots use actual saved results; see the validation artifact and held-screens directory.

This is a loopback demonstration release candidate. Public deployment, native-language validation, independent scoring, comparator execution and repository license selection remain unresolved.
