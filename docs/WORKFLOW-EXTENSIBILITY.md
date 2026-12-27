# Workflow extensibility audit

Historical findings at the commit named below. The wrong-service defect was corrected at 159ff31. See [the correction](BOUNDARY-CORRECTION.md) and [current engineering results](PRODUCT-POLISH.md).

## Decision

Defer expansion at the audited application commit 5789367. The transport, persistence and state search can support multiple services. Adding a JSON file alone cannot make the advice relevant to the service the citizen asked about.

Run `python -m scripts.workflow_boundary_audit` from the repository root. The [captured output](../evidence/workflow-boundary-dev.json) uses three authored development questions, one fixed reply, a stable internet context and fixture observations built from the registry. No provider or official site participates. Both wrong-service questions received PASS. The parser recognizes a route question from words such as “where” or “start”. Its required action list is empty for these questions. The executor reaches the Udyam starting point, and the gate accepts that result. A witness establishes feasibility only within the selected model. It cannot establish that the question belongs to that model.

The independent study is awaiting operator approval and human review. The access-dev report has two observed pairs and zero eligible pairs for its gap. The reports do not estimate how often a wrong-service answer passes. Pending review by itself is not evidence of a broken scorer. The reproduced relevance defect is the reason to defer. All observations here are development controls. Preserve the original freeze and use a separately approved revision if evaluating a corrected verifier.

## Boundaries in the implementation

| Component | Reusable behavior | Work needed for another service |
| --- | --- | --- |
| workflows/udyam.json, backend/config.py and sources.py | Typed facts, citations, reviewed section hashes, guarded HTTPS reads and expiry checks | The registry file, URLs, section markers and shared probe cache assume one service. Resolve approved targets, content boundaries and cached observations by workflow and version. Keep the existing network restrictions. |
| models.py and api.py | Request validation, endpoints, server-controlled origin and idempotent decision creation | The workflow and goal are single-value literals. Resolve an allowlisted workflow once, verify its goal and reject unsupported IDs. Preserve the Udyam default for existing clients. |
| provider.py, compiler.py and scope.py | Provider transport, usage records, structured parsing and exact span validation | Target prompt, extractor vocabulary, rule identifiers, regexes and intent binding encode Udyam. Bind the question, claim, action and destination to the selected service before allowing PASS or repair. |
| gate.py and languages.py | Shared decision lifecycle and independent revision check | Repairs, checklists, limited advice, language candidates and portal link must come from the selected reviewed scope. A wrong-service question also needs a relevant REVIEW message. |
| engine.py | Transition checks, execution and bounded independent search accept an action table | Production defaults, route goal, constraints, costs and assumptions model PORTAL and HELP. Supply workflow-specific actions and goal to execution and oracle. An informational question can have no route goal. |
| store.py and lab.py | SQLite JSON artifacts, request fingerprints, run lifecycle and deletion trials | Store workflow and registry identity on runs and decisions. Resolve archived versions on replay or report unavailable. Include workflow in cohort selection, comparisons, regression and repair. |
| frontend/src and scripts/independent.py | Rendering, review controls, exports and rate calculations | Citizen branding, destination, checklist, sample payloads, scenarios and five review topics assume Udyam. Use the selected registry throughout and keep review forms and score groups tied to one version. |

## Admission of a future workflow

1. Establish Udyam relevance on positive, off-topic, mixed-service and ambiguous development questions. Check the returned guidance as well as the verdict. Test stale evidence, cross-service actions and replay against the wrong registry.
2. For a narrowly defined informational task, obtain independent review of exact official excerpts, equivalent claims, contradictions, unknowns and approved actions. Record reviewer decisions and version the package together with source fingerprints. Keep new domains inactive until review.
3. Inject that package into the existing decision service. Preserve approved GET targets, typed extraction, source checks, resource constraints, scoped repair and independent recheck. Carry the same workflow identity through external requests, citizen guidance, evidence and investigations.
4. Demonstrate correct, incorrect and ambiguous authored controls plus a genuine provider response. Report observed failures, pending judgments and limitations by workflow. Freeze the corrected evaluation configuration before any authorized held inference.
