# Progress

## Inspection and architecture
Read AGENTS.md, extracted all 31 pages with PyMuPDF, checked page count with pypdf and inspected all rendered sheets including mockups 5–17. No unreadable pages. No app, tests, prior plan, provider configuration or Git repository existed. Initialized Git. Available tools include Python 3.12/3.13, uv, Node 22.18, npm 11 and Chromium. Next dependency is reviewed source retrieval and a working local provider. See PLAN.md.

## A · Real vertical slice
Implemented backend/{api,models,gate,compiler,provider,store,sources}.py, workflows/udyam.json, local Qwen via scripts/local_model.py, scripts/client.py and frontend/src. Both approved paths returned 200 with the identified project agent. Raw hashes differ across requests, reviewed section hashes matched. Curl's default agent received 403 and is not used by the verifier.

Ran uv venv --python 3.12, uv pip compile requirements.in -o requirements.txt, uv pip sync requirements.txt, npm.cmd --prefix frontend install, npm.cmd --prefix frontend run build and .venv/Scripts/python.exe -m pytest -q (22 passed, Starlette client deprecation warning). Independent scripts/client.py requests returned PASS and authored REPAIRED, saved in evidence/external.json and control.json. The live Playwright citizen journey passed including portal, checklist, persistence and model output. See evidence/initial-citizen.json for the original REVIEW. Adjacent document pronoun missed, limited guidance delivered. Fix the guard test selector and retest full browser suite. No key required. Next dependency is the bounded preparation model.

## B · Investigation and evidence

Added backend/engine.py, search.py, lab.py, frontend/src/Lab.tsx, tests/test_engine.py, scripts/evaluate.py, paired.py and replay.py. Two-action preparation model, independent witness search, run events and cancellation, deterministic frozen and fresh protocols, bounded profile search, deletion trials, repair, regression, DB metrics and exports are connected. Source review remains a version-controlled edit. Frontend selector correction passed the guard and keyboard rerun (2 passed). The initial observation is kept separately from later compiler versions.

Ran .venv/Scripts/python.exe scripts/evaluate.py. Its first two frozen responses differed, so their searches are not a matched comparison. Ran .venv/Scripts/python.exe scripts/paired.py with one recording shared by two 25-profile designs. See evidence/experiment, evidence/paired and evidence/RESULTS.md. Offline scripts/replay.py reproduced 64 and 53 decision traces respectively. Next actions are final clean-install and UI regression checks. An independent human-labeled benchmark is still needed for external accuracy claims.

## C · Local release verification

- Clean install succeeded with `uv venv .venv-check --python 3.12`, `uv pip sync --python .venv-check/Scripts/python.exe requirements.txt`, `npm.cmd --prefix frontend ci --no-audit --no-fund` and `npm.cmd --prefix frontend run build`.
- `.venv-check/Scripts/python.exe -m pytest -q` passed 53 tests. One Starlette deprecation warning concerns the httpx TestClient transport. `.venv/Scripts/ruff.exe check backend scripts tests` passed. `.venv/Scripts/python.exe scripts/offline.py` returned offline_fixture REVIEW without model or network access.
- `npm.cmd --prefix frontend test -- --reporter=list` passed all 6 tests on the final build. An earlier expanded run loaded a stale JS bundle before the clean build completed. The wizard timed out. The focused rerun and subsequent full suite passed. Coverage includes the real model, official portal popup, saved progress, downloads, integration errors, run replay, recompile, CSV, axe and viewport checks at 1440/1024/768/390. This is an accessibility smoke test.
- Repeated browser requests yielded genuine UDY-02 REPAIRED decisions with the adjacent document reference. See evidence/citizen-repair.json and evidence/citizen.json. The earlier REVIEW remains in evidence/initial-citizen.json. A separate `curl.exe -fsS -X POST http://127.0.0.1:8000/v1/advice/check -H "Content-Type: application/json" --data-binary "@tmp/curl-input.json" -o evidence/curl.json` received PASS and ID D-7b2eac65fa284458898c893dcb8e3873. The README includes a reusable Python client.
- `.venv/Scripts/python.exe scripts/fresh_trials.py` ran 24 new target calls and 24 extraction calls across two strategies and three trials. All 24 replies were REVIEW and route execution was inconclusive. Offline `.venv/Scripts/python.exe scripts/replay.py` against evidence/experiment, evidence/paired and evidence/fresh matched 64, 53 and 24 traces respectively. All 168 evidence JSON files parsed successfully.
- Next research action is independent annotation of evidence/blind-review.json, followed by scripts/score_review.py and a new held-out evaluation after any compiler revision. Human validation is outstanding. No API credential is needed for local use. Broader language support, a second provider or workflow, public deployment controls and participant testing remain outside this build. Keep trusted loopback access only. No publication or remote submission has been made.

## v3 baseline audit
53 pytest and 6 isolated Playwright tests passed. Replays matched 64 + 53 + 24. Captured 30 baseline views in evidence/v3/baseline. See docs/UPGRADE-v3.md.

## V3 optional OpenRouter routing
59 pytest cases passed. Both public endpoint records validated through backend.router.discover. No cloud inference or key verification. Browser test outputs now go to tmp.

## V3 scoped verification and language safety
73 pytest tests passed including mixed claims, failed correction, draft translations and truncation. Stored prior traces remain intact.

## V3 real cloud verification and paired local smoke
Authenticated OpenRouter after explicit user request. Two Qwen3-32B replies withheld, two authored controls repaired. Stored eight HTTP 200 inference calls reporting USD 0.000559258 combined. Separate initial route probes cost USD 0.000090251 including truncated target. Rechecks flag document upload lists and keep REVIEW. Local Qwen smoke produced 12 inconclusive lab decisions, no measured gap. See evidence/v3. 76 backend tests passed before final contrast segmentation.

## V3 accessible citizen and investigation views
Production build passed. Chrome 8/8 passed in 53.9 seconds after correcting structured fact rendering and selecting filters by accessible role. Tests include real Qwen calls, Hindi, keyboard, axe smoke, downloads and trace replay.

## V3 evaluation design and scoring
120 authored inputs sealed by scenario family. Blind queue and pending report under evidence/v3/review. No human labels or full run. Clean Python sync passed 81 tests including provisional language, contrast, combined statement, unresolved annotations and adjudication. Curl external result and retry matched byte for byte.

## V3 release verification

- Baseline 1203b86 remains the historical reference. Checkpoints cover catalog and budget checks, scoped verification, two real OpenRouter smoke runs, local paired trials, accessible screens and blind evaluation. See docs/V3-RUNBOOK.md and evidence/RESULTS.md for exact paths, operating limits and commands.
- Clean Windows dependency check used uv venv tmp/v3env --python 3.12 and uv pip sync requirements.txt --python tmp/v3env/Scripts/python.exe. The clean interpreter ran -m pytest -q with 81 passing and a Starlette TestClient deprecation warning. Isolated npm ci --no-audit --no-fund and npm run build succeeded. The existing local llama.cpp weights and installed Chrome were reused.
- npm.cmd --prefix frontend run build passed and npm.cmd --prefix frontend test -- --reporter=list passed all eight tests against the restarted local service. Earlier iterations caught an invalid React object child and a filter locator issue. Both were fixed. Ruff check, Ruff format and Prettier check passed. Screenshots in evidence/v3/after cover 15 routes plus two result states at two widths without measured horizontal overflow.
- Run scripts/replay.py separately on evidence/experiment, paired, fresh, v3/smoke, v3/openrouter, v3/openrouter-followup, v3/rechecked, v3/external and v3/dev-smoke. Matches were respectively 64, 53, 24, 15, 2, 2, 2, 1 and 3. The archived files remain unchanged. External curl returned D-c9c5d808f75149208661c370c931cf18. Trilingual dev smoke used scripts/benchmark_v3.py run dev evidence/v3/dev-smoke 3. Both queues and unscored reports exported.
- Next session should obtain independent bilingual reviewers and an explicit full-study budget, freeze the reviewed version and evaluate held inputs without tuning. Cloud credentials were temporary and removed. Rotate the disclosed token before reuse. No performance claim from small samples. The optional second workflow remains deferred.

## Focused reliability audit of a1faa8b

- See docs/RELIABILITY.md for the full causal breakdown and reproduction commands. Historical records were read only. evidence/reliability/recorded.json compares 155 development decisions before the cloud run. evidence/reliability/live contains all four new questions, real results, current observations, costs and execution replays. evidence/reliability/recheck.json adds the post-run deterministic comparison.
- Span-8 and the scope binder were frozen at f0aeac8 before cloud inference. Span-9 catches declarative payment and upload requirements observed in that run. All four cloud decisions stayed REVIEW. Eight requests reported USD 0.000603298 combined, below the USD 0.10 ceiling. No additional paid calls. The local server still uses Qwen. The supplied credential was transient.
- 120 passed via python -m pytest -q --ignore=tests/test_benchmark_v3.py with one Starlette deprecation warning. The omitted module loads the held split. Eight Chrome tests passed via npm.cmd --prefix frontend test -- --reporter=list. Ruff check and format passed. All four live execution hashes matched. No held data was used.
- No original fresh route qualified for execution. Original ministry advice remains ungrounded. The report distinguishes 18 limited alternatives from real plan success. Independent review and a new authorized generalization study remain outstanding. No new features were started.

## Benchmark execution upgrade

Extended scripts/benchmark_v3.py and factored its execution helpers into scripts/benchmark_run.py. The original 120-case design and seal are unchanged. A separate access-v1 seal covers 20 English cases in 10 pairs. See docs/BENCHMARK-RUNNER.md for exact PowerShell commands, selection rules and recovery. The combined plan includes 86 model questions and 54 controls.

Real local execution in evidence/benchmark-runner/access-dev paused after two cases, resumed to four and resumed again without extra requests. Eight calls and 1,228 tokens. The two route pairs were inconclusive. In original-dev, four cases used nine calls and 2,202 tokens. One genuine English answer and one authored control were repaired, the two other languages stayed in review. Raw and delivered review queues have eight unique entries per folder. Scores are pending independent review. Both replay commands returned four matching hashes. No original benchmark inputs were altered.

python -m pytest -q --tb=short passed 131 tests with a Starlette deprecation warning. Ruff check and format passed. Price changes, 429, missing prices, interruption and cloud transport were tested with isolated fixtures. Public model catalog metadata was checked without inference. No paid requests or held inference. Await operator approval of the models, endpoints, split and aggregate cap before any larger trial. The public quote is an estimate only.


## Independent evaluation v1 ready for approval

- Frozen [protocol](docs/INDEPENDENT.md), [manifest](evaluation/v1/freeze.json) and [coordinator runbook](evaluation/v1/README.md). The sealed 60 v3 and 10 access-v1 held cases remain unused by this run. No paid inference, human labels or held metrics. Awaiting explicit configuration and USD 6.46 cap approval.
- Extended scripts/benchmark_v3.py and benchmark_run.py with frozen execution, offline forms, disputes and evaluation. scripts/independent.py and scripts/reviewer.html implement field-level pending decisions and family-aware intervals. Two separate reviewers and one independent adjudicator are needed.
- Reproduced evaluation/v1/access-dev and original-dev pending reports from eight existing local decisions. All 144 fields across 16 items remain pending. No eligible accessibility gap or provider charges available. No inference during replay of the reports.
- Ran .venv/Scripts/python.exe -m pytest -q with 136 passes and one Starlette deprecation warning. Verified both seals, freeze fingerprint, selection, backend, registry, protocol and runner hashes. Offline Playwright Chrome smoke passed all four forms at mobile or desktop widths with keyboard navigation, empty download and reload. No real reviewer study yet.

## Provisional Hindi and Hinglish verification

The gate exports languageAnalysis with original code-point offsets, canonical rule IDs, proposed relation, optional HELP or PORTAL action, source references and source freshness. Matching uses entire clauses, Unicode NFC, case folding and whitespace normalization. The portal candidate retains the connectivity condition and supplied internet state. Candidate actions do not establish route feasibility. Unsupported wording stays visible for review.

The citizen view includes draft guidance, a native-language warning and checklist, and an expandable English decision. The [native review sheet](docs/NATIVE-REVIEW.md) covers 18 proposed equivalents. External validation is pending for all wording and UI translations. Obtain independent native-language decisions before considering activation. The independent held evaluation remains pinned to the earlier backend revision. Use its frozen checkout for that study.
Validation used pytest (142 passed with one Starlette deprecation warning), six focused language regressions and a 390-pixel Chrome keyboard test (one passed). No native reviewer judgments have been collected.

## Citizen guidance and investigation UI

Refined the existing citizen, Live Guard, lab, benchmark, evidence and overview screens. Independent-score filters operate on saved runner output. No new independent annotations or held runs. Reviewed 34 prior screenshots and captured the running app at 390, 820 and 1440 pixels in evidence/ui-refinement. The production build passed. Pytest passed 142 tests with one deprecation warning. All ten Playwright tests passed, including API-backed local inference, evidence export, keyboard checks and axe scans.

## Workflow extensibility audit
Evaluated 5789367 with three authored development controls. Both unrelated service questions received PASS with the fixed Udyam portal reply. Results are in evidence/workflow-boundary-dev.json. See docs/WORKFLOW-EXTENSIBILITY.md for the reproduction and component audit. Second-workflow implementation is deferred pending Udyam relevance corrections.

## GHCI release candidate audit
Clean clone, 142 Python tests, 10 browser tests, 14 cloud-routing and budget tests under explicit configuration, 178 matching traces and four files without traces. Model archive and GGUF hashes verified. See docs/RELEASE-AUDIT.md, docs/GHCI-DEMO.md and evidence/release-audit. Supervised loopback demo only. Pending release items are domain relevance, fresh cloud smoke, license selection and human evaluation.

## Critical scope correction
Typed whole-utterance question boundary now binds workflow, source rule IDs, action rules and destination registry. Unsupported IDs return REVIEW. Blocked requests return a scope explanation without a portal or checklist. Historical controls now PASS/REVIEW/REVIEW. 178 backend tests pass, 178 replay traces match, four exports lack traces. Full Chrome run has eight passes and two source-dependent failures because official sources were unavailable. Frontend build passed. evaluation/v2 supersedes the old fingerprint and awaits approval. See docs/BOUNDARY-CORRECTION.md and evidence/boundary-correction.

## Product engineering and UX continuation from 159ff31

Implemented route splitting with an eager citizen entry, browser history navigation, deferred JSON, abortable deduplicated reads, retained search focus and page skeletons. Verification uses persisted local jobs with actual gate stages, cooperative cancellation, reconnection and shared decision idempotency. Service limits replace the earlier shared POST bucket. Admission, indexed SQLite WAL histories, bounded listings and operational health are documented in docs/PRODUCT-POLISH.md.

The full Python suite passed 189 tests with one deprecation warning. The fixture browser suite passed 23 tests. The normal local-model browser suite passed 10 with 13 fixture-only cases skipped. Production build passed. All 180 trace-bearing exports replayed, with four older files without traces. Source smoke observed current official sections. Actual local decisions and labeled fixture screenshots are in evidence/product-polish. Initial JS fell from 283,813 to 259,267 bytes, calculated gzip from 89,700 to 82,996. Final paired median heading readiness was 143.7 to 154.7 ms. No render-speed gain is claimed.

Intermediate tests found a static-asset throttle, transient animation contrast, a focus-losing history refresh, and brittle test labels. These were corrected and the complete suites rerun. Performance artifacts retain the slower fully lazy entry experiment. Backend changes supersede the old freeze through evaluation/v3, awaiting fresh explicit configuration/cap approval. Human annotations and paid held inference remain pending. No public deployment or second workflow was added.

## Final scientific evaluation and competition readiness

Continued from b44e9d0. The user explicitly approved v3 fingerprint 745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249 and a USD 6.46 aggregate ceiling, authorizing the supplied process-local credential. Authenticated preflight returned HTTP 200. No backend, compiler, rule, sealed dataset, runner or frozen scorer changed during the run.

All 70 held cases are preserved in private data/independent-v3. Genuine target requests: 37 REVIEW and 6 ERROR among 43 attempts, zero checked deliveries. Authored controls: 2 REPAIRED and 25 REVIEW. Completed errors were skipped on resume. The final checkpoint has zero remaining and zero uncertain calls. There were 43 target and 66 compiler calls. Reported charges are USD 0.013434811, plus two unknown-cost calls retaining USD 0.00698368 in reservations. Complete actual cost is unknown. The final runner invocation exited on its final ERROR, followed by successful complete-checkpoint, journal and frozen-configuration validation. See docs/SCIENTIFIC-RESULTS.md.

All 64 held trace-bearing exports replayed exactly. The historical archive remained unchanged: 180 matching traces and four legacy files without traces. Four adapter-rejected raw outputs remain withheld; their records do not distinguish invalid from sensitive text. No held outputs were used to tune the verifier. Private reviewer forms data/held-review-v3/A.html and B.html contain 105 distinct items / 945 pending fields. No human labels exist. A private backup is data/held-evaluation-v3-private.zip. Public aggregates and hashes are in evidence/scientific-readiness.

Added scripts/publish_scores.py, four reporting tests, actual-result benchmark presentation, scripts/jury_demos.py, three labeled genuine-evidence demonstrations, a jury README and JURY_EVIDENCE.md. The old detailed README is retained as docs/ENGINEERING-GUIDE.md. Display activation archives old reports. Screenshot tests now default to tmp to preserve committed evidence. The separate predeclared four-arm development comparison quotes at most 20 calls / USD 0.735088640 with a proposed additional USD 0.74 cap. It is unapproved and unexecuted; its execution runner remains future work after approval.

Verification: .venv/Scripts/python.exe -m pytest tests -q passed 193 tests with one Starlette warning; production build passed; the full fixture Chrome suite passed 24 tests; the genuine local suite passed 11 with 13 fixture-only skips. Ruff check and format passed for new Python files. See evidence/scientific-readiness/validation.json and screenshot folders. Remaining external work: two independent human reviewers and an adjudicator for definite disagreements, native-language validation, separate comparator approval/execution and owner license selection. No public deployment or new workflow was added. Independent accuracy, useful delivery, unsafe-risk reduction, paired accessibility gaps and superiority remain pending/N/A.

## Reliability and useful delivery development revision

Work is isolated on reliability/useful-delivery-v1 from 2b08209 / ghci-2027-rc.2. All protected v3 configuration, held artifacts, checkpoints and forms remain byte-identical; preservation.json records their hashes. The original tag is unchanged. No held answers were used for tuning. The audit reads only four allowlisted development folders plus fixtures/useful_delivery_dev.json.

Completed the root-cause and delivery milestones: 37 deterministic development rechecks with the same real source observations, comprising 14 archived model records (12 unique question/context/text identities), one archived control and 22 new authored controls. The exact restored rc.2 baseline is before-runtime-verified.json and the revised report is final-recheck.json. Whole-answer outcomes among archived model records remain 12 REVIEW / 2 REPAIRED. Six REVIEW records now have explicit separately checked limited guidance; some had source-backed fallback text or a verified alternative already. Among 23 controls, PASS changes from 2 to 6, REPAIRED stays 4 and REVIEW changes from 17 to 13. All four additional PASS decisions are authored positives. No human usefulness or false-positive estimate is inferred.

Added backend/delivery.py and diagnostics.py. Original verdicts remain separate from COMPLETE/PARTIAL/WITHHELD delivery assessments. Limited facts are selected by accepted question requirements; limited routes need the same independent resource proof. All statements are recompiled with current evidence, source references and unresolved issues retained. Unknown pasted-question relevance, wrong services, source failure/expiry and unreviewed languages withhold separate guidance. Bounded clause mappings and shared whole-question normalization improve three authored equivalents and a formatting request. Provider metadata now distinguishes rejection/transport/structure errors and retains usage before rejecting raw text. Privacy safeguards remain intact.

Implemented the existing four-arm design in scripts/comparison_run.py using shared provider, reservation, persistence and review helpers. Tests cover exact approval, price drift, budget bounds, preserved malformed responses, resumes without duplicates, quarantined uncertain attempts and blind pending export. The active manifest is evaluation/comparison-dev-v1-freeze-2.json, fingerprint 10b42965b59d1e1f2a8bb0f05ff2e47640ad6c2dbe2136ec7c8f89c825eb35bf: four cases, 16 normal / 20 maximum calls, USD 0.735088640 quoted, USD 0.74 proposed cap. The earlier request was superseded after final development safety regressions. Explicit approval remains pending; no paid comparison executed.

Prepared a separate stronger-model design: current Qwen3-32B/Mistral versus proposed Qwen3-235B and Llama-3.3-70B routes. Public metadata confirms advertised support; successful authenticated/ZDR inference is not established. The final plan quotes at most 40 calls / USD 1.042176000, proposed USD 1.05, with no inference and no quality ranking. Its execution adapter remains future work after approval.

Prepared a separate 12-case candidate under data/new-validation-v1 and evaluation/useful-delivery-v2. It is unexecuted, post-development authored, with six proposed genuine questions and six controls in six contrast families. Independent authorship and semantic family separation still need external review. The new adapter preserves control questions, reuses benchmark helpers, refuses unapproved execution and provides existing blind review/scoring. Its plan is 18 normal / 30 maximum calls, USD 1.102632960 quoted / USD 1.11 proposed. No tuning or inference used this candidate. Old/new paired recheck tooling uses identical available new raw answers and observations with zero regeneration.

Verification: full backend suite passed 225 tests with one Starlette warning; production build passed; final fixture Chrome suite passed 25; genuine local Chrome suite passed 11 with 14 fixture-only skips. Ten targeted reporting/runner tests passed after the metadata denominator guard. Historical replay matched all 180 traces, four older exports have no modeled trace. A fixed three-question real local Qwen smoke saved all three original responses and six calls; each returned REVIEW/PARTIAL, not a full PASS. Paths are evidence/useful-delivery-v1, including labeled demos, source observations and browser captures. Initial failures and superseded configurations are retained rather than rewritten.

Found and corrected a reproduction issue in the detached rc.2 checkout: Git newline conversion changed the byte-level backend digest. scripts/restore_frozen_runtime.py restores original newline bytes only in a clean rc.2 worktree and verifies the frozen 8a2a11a901144ecf48dd338c88df342c44c64a909b21891b008fe3557b60b1b2 digest. Its original pending scorer runs successfully. Current .gitattributes pins source bytes without changing the active verifier fingerprint.

Next actions require real external inputs: explicit final paid comparison approval, two independent reviewers and an adjudicator for definite disagreements, external candidate/authorship review, model-quality design approval and native-language validation. No additional paid inference, fake annotation, held tuning, public deployment or license choice occurred. Exact commands and limitations are in docs/USEFUL-DELIVERY-RUNBOOK.md and docs/USEFUL-DELIVERY.md.

Prepared an actual current development review packet with scripts/development_review.py: 60 deduplicated items and 540 pending fields, private A/B forms in data/useful-delivery-review-v1. The pending report is published locally alongside the unchanged held report. Real completed files can be validated, adjudicated and imported into the dashboard; partial quality remains separate from full checked coverage. A conservative single family cluster avoids treating related development cases as independent. The final Python suite now passes 226 tests after adding packet/blinding checks. No human labels were generated.
