# CrashTest AI jury evidence

Current source-review corrections and six labeled demonstrations: [Jury quick start](docs/JURY-QUICKSTART.md), [actual corrections and limitations](docs/CODE-REVIEW-RESULTS.md), [separate proposed experiments](docs/CODE-REVIEW-RUNBOOK.md). The current verifier reconciles question/profile connectivity and distinguishes recommended actions from conditional references. No new paid study or independent human score is claimed.

All paths are repository-relative. The historical rc.2 verifier and 70-case cloud held run remain frozen under evaluation/v3. The current reliability development revision is separate and has not been independently evaluated. All human judgments remain pending; the comparator study has no paid approval.

| Competition claim | Actual evidence | Reproduction | Limitation |
| --- | --- | --- | --- |
| A citizen app and external client call the same decision service | backend/api.py, backend/jobs.py, tests/test_operations.py, evidence/product-polish/live | Follow README, use the citizen app and POST /v1/advice/check | Trusted loopback workspace, shared local history |
| A real model can produce an incorrect fee recommendation | evidence/reliability/live/D-c745a9177c2a40e6865feb1c5bb0171e.json | Inspect the captured target HTTP 200 response, request settings and unmodified text | Archived development response, not fresh jury-time inference |
| The current compiler identifies its exact conflict against an official excerpt and withholds unresolved advice | evidence/scientific-readiness/demonstrations.json, factual.currentRecheck | Run scripts/jury_demos.py with a new output filename | Deterministic recorded recheck, zero new model calls, no human accuracy estimate |
| A genuine local development answer was repaired and rechecked | evidence/benchmark-runner/original-dev/D-abfc4233bee341919899c5590d84978e.json | Inspect original fee claim, UDY-01 finding, revised answer and recheck; replay the folder | One development example at the archived revision |
| The route engine can identify a blocked instruction with a verified modeled alternative | evidence/paired/D-8036d9e4f7d84ebdbf7b17a697b8da3f.json and demonstrations.json, accessibility | Run scripts/replay.py evidence/paired | Archived frozen response, hypothetical confirmed help, finite starting-route goal |
| Wrong-service answers are withheld in the current bounded scope | evidence/workflow-boundary-dev.json, evidence/boundary-correction/after.json, demonstrations.json, abstention | Run python -m scripts.workflow_boundary_audit | Authored controls and a narrow grammar, not broad multilingual understanding |
| Official observations are checked for reviewed section integrity and freshness | workflows/udyam.json, evidence/scientific-readiness/sources.json | Run scripts/live_source_smoke.py with a new output path | Reachability and section matching do not establish appointments or completion |
| The evaluation runner preserves attempts, available original/final pairs, checkpoints and usage | scripts/benchmark_v3.py, scripts/benchmark_run.py, evidence/scientific-readiness/held-receipt.json, private data/independent-v3 | Run pytest tests -q; evaluate and replay the preserved held folder | 70 completed attempts, 6 operational errors; four rejected raw texts withheld; two calls have unknown cost |
| Two blinded reviewers and a separate adjudicator can produce independent labels | scripts/reviewer.html, scripts/independent.py, docs/REVIEWER-QUICKSTART.md, private data/held-review-v3 | Give A.html and B.html to separate reviewers; use disputes and evaluate after their real labels return | 945 held fields and 144 separate development fields pending; no independent accuracy or risk-reduction score |
| A smaller citizen entry avoids loading investigation code at startup | evidence/product-polish/performance-verified-paired.json | Follow the paired measurement procedure in docs/PRODUCT-POLISH.md | Five loopback pairs. Heading readiness did not improve in that sample |
| Genuine cloud adapter calls have been captured on pinned target and extractor routes | evidence/scientific-readiness/authorized-preflight.json, held-receipt.json, held-scores.json | Inspect preserved manifest, calls and checkpoint in private data/independent-v3 | 43 target and 66 compiler calls; only aggregate results are published while review is pending |
| Baseline comparisons have a separate development design and budget | benchmarks/comparison-dev-v1/design.json, docs/COMPARISON-DEV-v1.md, evidence/scientific-readiness/comparison-plan.json | Run scripts/comparison_plan.py with a new output path | No comparator inference, human labels or superiority result |
| The interface handles failures with honest states | frontend/tests/polish.spec.ts, frontend/tests/resilience-ui.spec.ts, evidence/scientific-readiness/screens | Run the explicitly labeled fixture E2E suite | Authored fixtures establish UI behavior rather than live provider reliability |
| Archived modeled decisions can be replayed | evidence/scientific-readiness/replay.json | Run scripts/replay_all.py with a new output path | Deterministic internal consistency, not real citizen success |
| REVIEW can deliver separately verified, relevant limited guidance while retaining original issues | backend/delivery.py, evidence/useful-delivery-v1/final-recheck.json, frontend/tests/useful-delivery.spec.ts | Follow docs/USEFUL-DELIVERY-RUNBOOK.md; inspect delivery.status and each statement's checks/evidence | Six archived development REVIEW records; not six new correct responses or independently measured usefulness successes |
| The revised live application performs this separation with a real local model | evidence/useful-delivery-v1/local-smoke/manifest.json and its three D exports | Run a fixed local development request on the revised app | Three attempts, all REVIEW/PARTIAL; no new full-answer PASS or superiority claim |
| Known equivalent wording can be accepted without trusting model confidence | fixtures/useful_delivery_dev.json, tests/test_useful_delivery.py, development-summary-final.json | Run development_audit.py against restored rc.2 and revised source | Four additional authored positive PASS cases, including one question-format fix; not a genuine failure-rate estimate |
| The four-arm comparison runner is executable with explicit budget approval | scripts/comparison_run.py, tests/test_comparison_run.py, evaluation/comparison-dev-v1-freeze-2.json | Run the plan and approved execution commands in the current runbook | Authored transport tests establish execution behavior; paid study and human labels remain pending |

## Three demonstrations

The five strongest defensible claims are:

1. The citizen application and external REST client use the same functioning verification service.
2. An archived genuine model fee error is linked to the exact official conflict and safely withheld by the current recheck.
3. A genuine local development answer has a preserved original, correction and successful archived recheck.
4. A frozen genuine answer has a reproducible modeled accessibility counterexample and an independently searched finite-model alternative.
5. A frozen 70-case cloud experiment preserves failures, costs and provenance, with independent human outcomes explicitly pending and zero genuine checked deliveries disclosed.

A. Open demonstrations.json at factual. Read the archived real Qwen3 fee claim and the current UDY-01 conflict span and excerpt. Show the REVIEW result and remaining unknowns. For a recorded completed repair, open the local original-dev artifact linked above.

B. Open accessibility in the same file. Hold the genuine original answer fixed, show internet none and the blocked PORTAL step, then the oracle's HELP witness. Explain the confirmed-assistance input and hypothetical travel assumptions. The evidence does not establish a real local appointment.

C. Open abstention and show the three actual current REVIEW results. These are authored wrong-service and ambiguous controls. Contrast the original boundary audit with the recorded correction only as a development regression.

Use screenshots for a visual introduction. Open JSON and replay output for technical inspection. Introduce every archive, fixture and offline recheck using its recorded origin.

## Current scientific conclusions

The repository demonstrates working source-linked detection, repair examples, modeled feasibility investigation and conservative scope abstention. The held run produced 37 REVIEW and 6 ERROR among 43 genuine model attempts, and 2 REPAIRED and 25 REVIEW among 27 controls. Genuine checked-delivery coverage was 0/43. Those two repairs are authored controls. The 105 held review texts have 945 pending fields. The development display bundle remains a separate eight-decision population with 144 pending fields. Unsafe risk, independent precision/recall, false positive rate, useful safe delivery and comparative superiority remain pending. The five held accessibility pairs have no eligible adjudicated gap. See docs/SCIENTIFIC-RESULTS.md.

The new development revision does not rewrite those outcomes. Its six demonstration categories are in evidence/useful-delivery-v1/demonstrations.json: correct advice, detected conflict, rechecked authored repair, mixed partial guidance, constrained route and wrong-service abstention. Each declares its origin. Current full-answer generalization, missed-error rates and independent useful delivery remain unmeasured. The separately sealed candidate was authored after development and still needs external review before it can support an independent unseen-evaluation claim.

Compiler-supported and unresolved counts in the UI are observed detector classifications. They are not human correctness labels. Actual provider costs remain unavailable wherever the original provider did not report them. No citizen adoption or service-completion outcome has been measured.
