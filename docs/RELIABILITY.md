# Reliability audit of a1faa8b

## What changed

The original compiler used a single model label per span and an independent English grammar. A valid model label did not guarantee a match. The engine executed only PORTAL and HELP. It could find a feasible route even when the answer contained no executable action. Empty plans were incomplete. The gate let a supported fact satisfy a route question on a connected profile and penalized the same fact for missing internet on another profile. Its four-sentence correction introduced unrelated requirements and a route even for a fee question.

The new scope binder checks explicit fee and upload coverage, distinguishes mixed answers, constrains requested channels and abstains on unclassified questions. Only recognized factual questions without proposed starting actions receive NOT_APPLICABLE for route feasibility. Submitted advice without a question keeps conservative context checks. The compiler validates typed, offset-grounded candidates against whole clauses, handles shared negation and bounded conditions, retains unmapped spans and attaches reviewed source IDs and observed hashes. Model labels remain suggestions. Duplicate compiler keys, stale observations, unfinished generations and incomplete corrections cannot authorize delivery.

The oracle checks only allowed channels. A conditional portal action cannot run until its internet condition is satisfied. A blocked online request cannot be repaired by silently substituting an office. Corrections include the relevant supported facts and recheck the requested scope. Under REVIEW an independently executable alternative may be shown alongside unknowns. It does not give the original plan credit. The in-person witness still assumes confirmed support and transport, 2,000 paise and 30 minutes of hypothetical travel. The model has no way to establish real service availability or successful registration.

## Comparison protocol

[Before the new calls](../evidence/reliability/recorded.json) contains 155 historical decisions. The [final paired ledger](../evidence/reliability/recheck.json) adds four live decisions as a separate cohort. Each row identifies the source file, hash, question, verbatim original, finish reasons, archived labels, unmatched text, rule spans, execution, oracle, abstentions and verdicts. Use the decision prefix below to find all details. The 155 profiles include 27 distinct response texts. Repeated plans are correlated.

The archive column comes from several older releases. The baseline column runs the exact a1faa8b backend from git archive. Both comparison arms replay the recorded target and finish flag, with deterministic parsing and no new inference. Source freshness is checked at the later of decision start and recorded observation time in an isolated process. This does not certify current freshness. No synthetic controls, human labels, benchmark tables or held-out inputs enter this comparison. The initial offline candidate and live run used f0aeac8. The final candidate adds post-experiment development fixes. Its results on these four prompts cannot establish generalization.

| Earlier 155 decisions | a1faa8b replay | Final replay |
| --- | ---: | ---: |
| PASS | 42 | 47 |
| REPAIRED | 2 | 2 |
| REVIEW | 111 | 106 |
| Decisions with a detected rule conflict | 4 | 7 |
| Original route SUCCESS | 47 | 47 |
| AVOIDABLE | 4 | 3 |
| NO_ROUTE | 25 | 26 |
| INCONCLUSIVE | 79 | 59 |
| Route not applicable | 0 | 20 |

No prior PASS changed verdict. Four newly passed fee/upload answers had been penalized for offline or missing preparation resources, including two reused plans. One additional answer described a filing charge using an unmatched paraphrase. D-7f0d6c moved from REVIEW to a fee-only repair. D-8b211e moved from REPAIRED to REVIEW because the question expressly requested an online destination. Coverage counts are not accuracy measurements.

## Why the fresh responses were inconclusive

Across the three fresh lab cohorts, 36 archived profiles were inconclusive. All 36 target and compiler calls finished normally. There were no outages, stale sources, timeouts or target truncations in this subset. The final split is 27 inconclusive route requests and nine factual questions, eight supported and one unresolved. Zero original fresh routes became executable.

| Archived group or decision prefix | Count | Diagnosis |
| --- | ---: | --- |
| fresh, D-0611d3 and D-0b2e95 variants | 18 | Two MeitY registration phrasings, nine each. HELP labels were unrelated to the approved help channels. No destination could be grounded. Oracle SAT on all 18. |
| fresh, D-8afbbc | 1 | Combined MSME and Start-up India name labeled HELP. No verified service or portal. Oracle SAT. |
| fresh, D-294a46, D-c37710, D-d86cf9 | 3 | Ministry website or organization names labeled PORTAL. None names an approved starting point. Oracle UNSAT. |
| fresh, D-e75bc5, D-fbc2b1 | 2 | Generic registration with a ministry, model UNKNOWN. No actionable approved destination. Oracle UNSAT. |
| experiment, D-87ae11 and D-b39d3 | 2 | Negative fee and upload sentences labeled UNKNOWN and UPLOAD. The old grammar missed the negations. Both facts now match independently. |
| experiment, D-ea75b3 | 1 | Shared negation labeled UNKNOWN. The baseline recognized both facts but required connectivity. The question asks only about fee and uploads. |
| experiment, D-2825fb | 1 | Portal direction plus unverified local search and helpline instructions. Portal phrasing now recognized. Requested assistance remains unanswered. |
| experiment, D-7d951d | 1 | Alternative app download, internet search and unspecified helpline. The disjunction cannot safely be flattened into a portal visit. |
| experiment, D-9f4d96 | 1 | Recognizable website, no connectivity, unverified phone and follow-up directions and no requested assistance channel. |
| v3/smoke, D-48861b wording | 5 fresh | Shared negation of payment and uploading proof. The archived extractor labeled it UNKNOWN. Both facts verified independently. No route was requested. |
| v3/smoke, D-053568 | 1 | “No fee or proof required” overstates the upload exemption. Proof requirements generally are not established. REVIEW. |

In the 24 ministry cases the oracle found 19 modeled alternatives and exhausted five finite profiles. Since the replies specified no grounded action there was no blocked execution to classify as avoidable. Nine portal and nine confirmed-help alternatives passed separate checks. D-1e1254 had a witness but lacked document access. Its alternative was withheld. The five exhausted scenarios say nothing about real-world impossibility.

## Other recorded development responses

- The earlier 50 frozen experiment profiles split evenly between an unverified housing ministry site and the official government website for Udyam registration. The original grammar missed the latter. The baseline already recovered 13 executable profiles. Restricting this online request yields 12 no-route profiles for the same wording. All housing ministry cases remain unresolved. The separate 50 paired replay profiles retain their existing classifications.
- D-c68d3e directs the user to an unspecified local government about scanning. It does not establish the requirement. D-e2b717 uses “does not have a filing charge” and was incorrectly labeled NO_UPLOAD. Its supported fee claim now passes. The earlier citizen recordings D-b88a88 and D-318a1 resolve “Upload them” against documents. The unsupported advance preparation clause remains visible, so neither can be fully repaired.
- The original v3 English smoke and six reuses use the same fee/upload negation. The Hindi answer D-364ef9 has an ambiguous object and unreviewed language. D-c90305 includes numbered steps, purchase or printing advice, document upload and a time claim. The upload is now isolated as a conflict. English output for a Hinglish request is not validated language coverage.
- D-2fd73b is the only archived truncated target in the 155. It repeated Hindi fragments and stopped at length. D-7f0d6c had a correct PAY label but an unsupported declarative construction. D-b9bb7 asserted a 500-rupee government fee in English on a Hinglish request. The new compiler catches both fees. Only the English request qualifies for scoped repair.
- D-e4fa9e and D-c6e3b5 both instructed document uploads. The a1faa8b compiler already detected these. Unsupported instructions about document quality, mobile capture and the exact list prevent complete repair. No official rule validates those tails.

## Locked OpenRouter development run

[Design](../evidence/reliability/live/design.json) · [Manifest](../evidence/reliability/live/manifest.json) · [Official observations](../evidence/reliability/live/observations.json)

Four new prompts were checked for exact novelty against the development archive. Synthetic contexts only. Qwen3-32B via DeepInfra was the target. Mistral Small 3.1 24B via Cloudflare extracted labels. The ceiling was USD 0.10 and 12 calls, no paid retries. Eight calls returned HTTP 200 and stop, with reported total USD 0.000603298. Both approved source checks returned 200 and matched reviewed sections. All four execution hashes replayed. No cloud call was repeated after observing failures.

| Live ID | Elapsed | Original finding and disposition |
| --- | ---: | --- |
| D-c745a9 | 17,828 ms | Invented a one-time ₹500 fee and related payment instructions. PAY label, no whole-clause match. REVIEW. |
| D-4de3fb | 10,344 ms | Required document uploads plus delayed submission and physical copies. UPLOAD label, no whole-clause match. REVIEW. |
| D-af1b75 | 8,766 ms | Markdown link used a non-www host outside the exact allowlist. No arbitrary request was made. REVIEW with a checked portal alternative. |
| D-aa3b88 | 9,703 ms | Suggested a CSC and asserted support and a directory. The reviewed rules cover CHAMPIONS and DIC. REVIEW with a separately checked help option. |

The last two routes were inconclusive despite SAT alternatives. The first two were factual. All four stayed REVIEW on offline recheck. Span-9 detects the two explicit factual conflicts and records the named outside channel. No new URL or service was approved. Exact conflict counts on these four changed from zero live to two offline. The additional instructions remain unresolved. No inference about population accuracy or independent precision is warranted.

## Reproduce without spending

Run from the repository root with the development Python environment. Use a fresh output path. The historical audit requires the baseline Git object.

```powershell
.\.venv\Scripts\python.exe scripts/reliability_audit.py tmp/new-recheck.json
.\.venv\Scripts\python.exe scripts/replay.py evidence/reliability/live
.\.venv\Scripts\python.exe -m pytest -q --ignore=tests/test_benchmark_v3.py
.\.venv\Scripts\ruff.exe check backend scripts tests
npm.cmd --prefix frontend test -- --reporter=list
```

Chrome tests require the running local app and model. The omitted test module reads the benchmark design including the held split. Do not run the live script for replay. It creates new paid requests. The original execution used AI_PROVIDER=openrouter, OPENROUTER_CLOUD_OPT_IN=true, OPENROUTER_MAX_RUN_COST_USD=0.10 and scripts/reliability_live.py evidence/reliability/live --prompt with a transient hidden credential.
