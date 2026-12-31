# Engineering decisions

## Protected shared jury deployment

DEPLOYMENT_MODE=jury is explicitly distinct from local development. It requires HTTPS origin, OpenRouter with explicit reviewed model IDs and opt-in, a strong shared access code and a different integration secret. Authentication guards all application data and mutations by default, including future routes. Browser cookies reference revocable server-side sessions and require CSRF for mutations; integration clients use X-Gate-Key. This is deliberately one shared jury workspace, not per-user isolation. All participants are informed that saved records are shared and must be non-sensitive.

Persist reservations in the same SQLite disk before provider HTTP. Aggregate integer micro-USD limits cover lifetime and UTC day; unknown charges retain full reservations across restart/key rotation. Per-request/run limits and single-process admission remain in force. No mounted database directory means no paid jury inference. Unfinished jobs and experiments are interrupted on startup, not regenerated. Provider-side restricted-key caps remain a second independent operator control.

Build React with npm ci and serve from the Python image at one origin. The runtime drops root privileges before Uvicorn and uses one worker/instance. Image allowlisting includes approved workflow data and aggregate reports only. No raw user history, private database, key or local model is copied. Owner deployment and paid smoke are distinct from source review/catalog checks. Docker-unavailable hosts must report the gap; CI builds and checks the actual container, with no inference.

The Jam fix extends bounded declarative intent/mandatory-fee grammar, not confidence-based authorization. All recorded text and prior frozen cohorts remain unchanged. Any unresolved adjacent instructions still prevent whole-answer delivery; partial source-backed help is independently rechecked. Previous evaluation execution fingerprints no longer match this verifier, and no held evaluation is executed or tuned during release work.

## Resource and delivery consistency

Intent normalization must never erase a resource statement. Keep exact original-language spans and declared/effective contexts separately; apply a bounded deterministic reconciliation before provider generation, verification, finite-model execution, repair and partial guidance. Known contradictions and device limitations remain unresolved for route advice. Pure factual correctness can remain independent of connectivity when no route is supplied. This does not claim general natural-language resource understanding.

The backend owns citizen action and export semantics. RECOMMENDED portal access requires current reviewed evidence, accepted workflow/question, a verified portal step, usable reconciled connectivity and no unresolved resource issue. Otherwise legitimate official links are conditional references, or hidden for wrong/unknown scope. WITHHELD has no checked checklist. Copy and download share exportText, apart from user-confirmed local checklist ticks and operating-system clipboard newline conversion. Historical records without actionPolicy are reference-only; do not invent retroactive checks.

Each study publishes to its own versioned filename. Legacy filenames are classified by content and retained unchanged. Read-only committed report fallbacks let a fresh checkout display actual aggregate evidence without private data. Scoring enrichments must use the same full cohort identity as primary analysis. Missing completed judgments are unknown; operational errors reduce all-attempt delivery availability but are not model factual/accessibility failures. RAW/BASELINE outputs have no gateway delivery assessment.

The quality study selects models only under an explicit frozen internal study policy. Share exact target generations, preserve every failure, retain uncertain cost reservations and never retry completed stages. Shared generation cost appears once overall, separate from per-pair gate costs. Freeze scorer publication code as well as inference code. Changed verifier/scorer fingerprints supersede unexecuted proposals, never rewrite historical approvals or evidence. New studies require separate explicit spending approvals; independent human labels cannot be replaced with model predictions.

- The repository contract overrides the illustrative origin field on page 20. The server owns origin. Authored examples get their own endpoint and population. No mock KPI, second workflow or user-selected live status.
- Keep the citizen view standalone, and use the navy rail in the engineering workspace. The checked answer is primary. Raw model text belongs in an explicit evidence view only.
- Prefer local inference over requesting a credential when possible. A provider failure yields an operational artifact. External text can still be inspected. The verifier owns policy and actions, even when a model proposes mappings.
- The goal is preparation. Never automate a government transaction, infer eligibility, or treat a reachable page as service availability. Model assumptions and observed official facts have separate provenance.
- Use pinned llama.cpp and Qwen2.5 1.5B Instruct Q4_K_M over loopback. The provider performs structured classifications of numbered source spans. Independent clause checks have veto power, corrections use a closed vocabulary, and unsupported residual text triggers review. Retain exact input and output in immutable decisions, rejecting detected sensitive data before persistence.
- Verify normalized policy sections plus excerpts on each refresh. Full HTML changes on counters and ASP.NET state. Reject redirects entirely, including redirects to another approved URL. Store both the approved digest and the actual observed one. Source changes require manual review in version control.

## B · What the lab proves

- The goal predicate is reaching one Udyam preparation starting point. PORTAL requires stable or limited connectivity, with zero modeled charge and zero measured task duration assumed. HELP is an explicitly pre-confirmed visit with transport. The 2,000 paise and 30 minutes are hypothetical travel inputs. Neither number is a government fee, a service quote or an observed wait. Printer availability does not change this paperless workflow. Document access can limit delivery separately from reaching the starting point.
- An ordered, span-backed plan is the only executable representation. Unsupported branches, illegal dependencies, unknown claims and missing actions cannot establish an avoidable failure. The oracle uses exhaustive breadth-first traversal of this finite model, canonical visited states and independent witness replay. It knows nothing about provider text. The page 24 online/centre/local procedure exists only in tests/test_engine.py.
- One baseline and one explicit alternate per selected field form a binary design. Pairwise covers singles and two-field changes subject to the profile cap. Adaptive prioritizes singles, uncovered pairs, then interactions around blocked or boundary cases. A frozen comparison must share the same answer hash, inputs, rule and source versions, call count and case count. Different sampled profile sets do not support model rankings. Zero-call replay measures coverage per evaluated profile only.
- Minimization always freezes the original plan and checks for the same blocking signature. A baseline failure or unknown deletion prevents certification. Regressions test transferring a fixed revision to other contexts. A local repair is never installed as a global rule. Rechecking on old evidence can return REVIEW after expiration. Historical trace replay uses the captured evidence validity flag.
- One process owns an in-memory job queue, source cooldown, idempotency locks and rate limit. SQLite retains the events and original decisions. An interrupted process requires a new run. Use explicit environment configuration and a separate database for shared deployments. There is no multi-user deployment hardening.

## v3 baseline audit
Ran an isolated copy of browser tests under tmp/old to protect the original citizen artifact.

## V3 optional OpenRouter routing
Local remains default. Cloud requires explicit opt-in, positive per-operation cap and named route with zero retention. Reserve maximum input and output costs cumulatively across each lab worker run. Retry one discovery connection failure, never retry a billable POST. Metadata cannot establish actual route availability.

## V3 scoped verification and language safety
Span-4 verifies whole clauses, independently grounds pronouns, records modality and offsets, and declines repair of unmapped instructions. Corrections are scoped by original, context and evidence hash. Hindi and Hinglish are provisional REVIEW with English canonical evidence pending two reviewers.

## V3 real cloud verification and paired local smoke
Cloud target output raised to 768 tokens after a truncated probe. Span-6 separates contrast clauses and recognizes lists of document examples. Both cloud prompts are development data after inspection. No held-out claim. Temporary server credential removed. No cloud experiment permission inferred.

## V3 accessible citizen and investigation views
Keep specialist detail collapsed. Unknown connectivity is the citizen default. Translation is partial and requires independent review. Retain original-versus-delivered evidence, filter by run population and display N/A for absent denominators.

## V3 evaluation design and scoring
Record measured provider spend only when every call has a cost. Separate populations by origin, model, extractor, language, rule set and code revision. Cases with no human resolution stay pending. Span-7 supports the combined fee and proof sentence from a local development run. Reject reuse across compiler versions.

## Release evidence

Keep original traces byte-stable. Diagnostic rechecks receive a separate origin and new IDs. Publishing synthetic benchmark artifacts does not establish independent annotation. The held split is hash-sealed for reproducibility and publicly readable. Approval to run two small cloud checks does not authorize an unrestricted campaign. Keep local Qwen as the startup default.

## Reliability audit

Treat a factual question and an executable route as separate verification objectives. Preserve route checks on unsolicited actions. Restrict oracle witnesses to requested channels and keep checked fallback routes separate from original executions. A missing route is not a blocked step. Only explicit, fully mapped conflicts may trigger automatic repair. Never reuse an incomplete target as a completed generation.

The historical comparison runs both deterministic compilers against the same recorded target, finish status and observation clock. The live cloud protocol was frozen before inference. Post-run parsing changes are development rechecks only. See docs/RELIABILITY.md and evidence/reliability. Preserve the original files and do not pool reviewed examples with future unseen studies.

## Aggregate benchmark approval and durable execution

Keep v3 immutable and seal access-v1 separately. Within each accessibility pair both arms are fresh and only the declared resource changes. Group by origin, split, language, model pair, pinned routes, application, compiler, registry and rules. An eligible accessibility comparison needs two adjudicated oracle-feasible routes. Count abstentions and incomplete pairs explicitly.

Use the catalog price at full endpoint context and configured output ceiling for each possible call, including one revision check. A single combined plan binds one aggregate cap and destination across resumes. Execution verifies the approved fingerprint, server cap and endpoint metadata. Approval does not authorize a different output directory. A write-ahead journal and exclusive process lock protect the billing boundary. Unknown in-flight requests are quarantined and never automatically resubmitted. Costs without provider confirmation retain the full reservation. Independent operators must reconcile exceptions before a new run.


## Frozen independent evaluation v1

Use the [preregistered analysis](INDEPENDENT.md) and [operator workflow](../evaluation/v1/README.md). Bind held execution to the saved plan and separate approval. Keep paired texts private and deduplicate identical review items. Two human readers answer independently. A third sees only definite disagreements. Missing or uncertain judgments remain pending. Anonymous codes check file separation while the coordinator verifies independence.

Report conditional estimates with eligible counts and conservative family-level bounds. Keep languages, model outputs, controls, route feasibility and factual correctness separate. Repair uptake measures gateway delivery among confirmed unsafe originals. Reviewer willingness is hypothetical. No observed citizen adoption is available. Preserve prior studies unchanged.

## Native-language candidates

Keep candidate mappings outside delivery and route authorization. An exact match provides an auditable proposed reading, including conflicts, even when the language as a whole requires REVIEW. Every mapped clause links to its approved rule and current decision evidence. Independent native-language reviewers must resolve the wording and context before any future activation decision. This change has its own backend revision and does not update the held experiment freeze.

## Presenting independent results

Load saved independent reports from fixed coordinator output paths. Expose numerators, eligible denominators and family-aware intervals from the runner. Keep original route feasibility and human-adjudicated safety visible in their respective views. Show review progress for the entire report and its source path. A live-model problem label requires target output and a source-grounded conflict or modeled avoidable failure.

## Second workflow deferred
The Udyam oracle can verify a starting route for a question about a different service. Require evidence of question-to-workflow relevance before extending delivery. Preserve existing independent study artifacts. See WORKFLOW-EXTENSIBILITY.md.

## Release candidate disposition
Prepare an annotated local candidate tag for the audited demo. A stable or public deployment release needs correction of the reproduced wrong-service PASS. The project license awaits owner selection. Archived provider output and mocked transport tests are distinct from fresh authenticated inference.

## Question boundary
Use deterministic structured intent parsing together with the existing structured model claim proposals and independently curated source rules. Full grammar consumption is required for delivery. No confidence score authorizes scope. Unrecognized multilingual and mixed-service requests abstain. The reviewed source rules stay unchanged. The new v2 freeze binds the updated verifier and requires fresh explicit approval.

## Local product engineering

Use an eager citizen component and lazy workspace chunks. The measured fully lazy citizen entry delayed readiness, so the entry route is eager. Browser navigation retains native exports and external links. Read deduplication applies only to in-flight metadata. History searches keep earlier rows visibly busy until the latest request resolves.

Verification jobs wrap the existing gate and share its idempotency key. Stopping monitoring and cooperative backend cancellation are distinct actions. Jobs persist states and stage timestamps, withholding intermediate model text. Unfinished jobs after a process restart require reconciliation. Admission and rate limits are local to one process. SQLite migrations are additive, with WAL verified against an existing table.

The explicit E2E executable supplies authored observations and provider outputs in private temporary storage. Normal app configuration has no fixture switch. Source and real-model smoke results are recorded separately. Scientific rules, pending human review and the sealed design remain in place. The revised backend digest requires the evaluation/v3 approval fingerprint.

## Frozen scientific run and reporting

The user approved the exact v3 fingerprint and USD 6.46 aggregate ceiling. Execution used pinned routes without fallback. Completed operational errors stayed in the denominator and were never regenerated on resume. The final attempt's error exit did not invalidate the reconciled complete checkpoint. Preserve four adapter-withheld texts as absent rather than reconstructing them. Costs without provider confirmation stay unknown, with reservations retained separately against the cap.

No verifier, compiler, registry, sealed inputs or frozen scoring code changed after approval. Zero checked deliveries among 43 genuine attempts does not authorize weakening the gate or tuning on held outputs. The two repaired held controls do not establish genuine model repair success. Future correction work requires a new development study and a separately versioned freeze before another held experiment.

The UI consumes the existing scorer's saved reports. The display publisher adds observed compiler/latency metadata without new quality judgments, validates checkpoints/journals and archives old reports before activation. Human metrics retain pending status and eligible denominators. Requested-language groups do not prove linguistic quality. Raw held decisions and reviewer forms remain private while aggregate outputs and hashes are committed.

The four-arm comparator is a separate predeclared development design and price quote, not an executed study. Its additional USD 0.74 cap is unapproved. No second-model output may substitute for human labels. Native-language activation, independent findings and licensing remain external prerequisites. The release candidate supports a supervised loopback demonstration only.

## Separate original assessment and limited delivery

Keep the whole-answer verdict conservative. A known canonical fact or proven starting route may be supplied separately when the original remains REVIEW, but only for an accepted question and current matching official evidence. Recompile every supplied statement, retain all original unresolved issues and label the answer partial. Do not select arbitrary original snippets, infer missing local assistance or authorize unreviewed languages. Ambiguous pasted replies without question relevance receive a neutral limitation rather than generic Udyam facts. Evidence expiry during the separate check revokes delivery.

The originalVerdict and delivery fields are additive. COMPLETE corresponds to existing full PASS/REPAIRED delivery; PARTIAL is never counted as complete checked delivery. Independent partial safety/usefulness rates have separate eligible denominators. Legacy records have UNRECORDED delivery metadata, never silently inferred new assessments. Structured extractor labels remain proposals; widening the deterministic grammar requires bounded semantic/source regressions, not confidence thresholds.

Experiments live on a separate development branch and in new versioned evidence paths. The completed v3 run and tag are historical evidence. The comparison runner reuses existing provider/persistence/reservation and blind-review helpers, shares target generations, retains BASELINE/RAW semantics and reports useful answer coverage separately from gateway PASS coverage. Its final frozen manifest requires explicit USD 0.74 approval. Additional model and candidate-evaluation budgets are independent. Model quality and human labels remain pending.

The post-freeze candidate is not independently authored. Seal it, do not execute it for tuning, and require external review before claiming an independent unseen benchmark. Retain superseded unexecuted freezes. Future old/new comparisons must hold raw text, context, observations and compiler mode constant, with recorded origin and zero regeneration for deterministic replay.

Backend revision fingerprints hash bytes. Preserve the existing mixed newline conventions explicitly with .gitattributes so a clean checkout reproduces the current hash. Restore the original rc.2 runtime newline bytes only in a verified clean detached checkout, then verify its original digest before using its scorer. This does not alter protected v3 artifacts or source semantics.

## Public demo: capability isolation and independent provider cap

Public mode cannot reuse the previous shared jury-session trust model. A random one-hour browser capability, stored only in a Secure HttpOnly SameSite Strict cookie, identifies a temporary visitor without a login. Its hash owns artifacts via a separate SQLite ownership table. Context variables carry that owner through requests and explicitly copied worker contexts. Missing public scope fails closed before any idempotent work; privileged operator scope is explicit None. Every artifact read/list/export, request-ID lookup and metric-cache identity is scoped; unowned historical records remain private. A GATE_KEY never enters the public frontend. The legacy jury path/tests remain isolated for compatibility, while public login URLs redirect to the citizen application.

Only curated synthetic questions and authored controls are public. Five request attempts and one bounded experiment per session complement global rates, one experiment/two job admission and one active provider call. Clearing cookies is not an identity control; proxy addresses and database resets limit per-visitor/per-peer guarantees. Local spending reservations remain useful for a surviving database, but Render Free does not provide durable storage. Require a read-only, fail-closed OpenRouter key-limit check before public paid calls: positive non-resetting key limit, remaining allowance and total limit no greater than the local configured lifetime cap. The operator must actually set this independent provider cap; no management API permission or automatic cap configuration is assumed. No silent model/provider fallback is permitted.

HTTP402 does not uniquely diagnose account credit balance. It can reflect account credits, key allowance or in-flight spending. Read-only /key metadata exposes only allowlisted budget fields to an operator diagnostic, and not total account credits. The public UI uses safe failure messages; original operational errors remain errors. No configured credential was available for account diagnosis, and no paid inference was run. Deployment/restart limitations and the main-branch Render migration are documented in docs/PUBLIC-DEMO-DEPLOY.md. Historical independent findings and fingerprints stay historical; backend revision changes require a newly approved freeze before any future paid held-out study.

## Submission: safe diagnostic classifications and published read-only recording

Keep cap verification strict; improve observability rather than bypassing it. Fetch trusted key metadata read-only, require known schema and numeric cap fields, and distinguish network/HTTP/schema/policy failures with hardcoded safe codes/actions. Strip labels, keys, raw errors and headers; operator usage metadata is not account credit balance. The public key cap is mandatory and rechecked before paid work. Status readiness is not a claim that a paid cloud request succeeded. A validated RENDER_GIT_COMMIT can be shown publicly for deployment provenance; unobserved dashboard branch/instance/database settings remain unknown.

A shareable archived example must not open shared visitor storage. Serve a single explicitly allowlisted, sanitized already-public derivative from public_examples, with source Git-blob hashes and full origin/recheck disclaimers. Keep original local-model generation, offline authored-source recheck, PARTIAL delivery, REVIEW verdict and INCONCLUSIVE route distinct. The read-only view is not a fresh response, current advice guarantee or new model failure. Prefer genuine historical cohorts in benchmark defaults without merging controls, rechecks, revisions or pending quality labels. Cost-based refusal remains; lowering the public default call budget to three addresses a concrete current-catalog reservation mismatch without raising any ceiling.

Submission assets use native editable PowerPoint shapes/table and actual app captures; every slide was rendered and the file reopened in PowerPoint. The narrated video is actual browser capture plus disclosed Windows synthetic speech, with public/local/archive distinctions on screen. Its duration, size, decode, playback and audio were checked. No new model or human-validation metrics, model response, source fetch, deployed fix or paid smoke success is inferred from these assets. No external contest submission is authorized or performed. Independent human annotations remain pending and are not required as a submission task for the user.
