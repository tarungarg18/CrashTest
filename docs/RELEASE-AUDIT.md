# GHCI release candidate audit

Historical findings at the commit named below. The wrong-service defect was corrected at 159ff31. See [the correction](BOUNDARY-CORRECTION.md) and [current engineering results](PRODUCT-POLISH.md).

**Disposition.** Suitable for a supervised, loopback-only demonstration with the scope defect disclosed. A general release remains blocked. The gate accepted an authored Udyam portal reply to both a passport and a voting question. Correct question-to-service binding and rerun the development boundary audit before promoting this candidate.

## Five claims for the jury

1. The citizen app and external client use the same FastAPI gate. The browser suite exercises a real local Qwen reply, the delivered answer, persistence, checklist download and official link.
2. For five bounded Udyam topics the verifier can link a recognized claim to its exact text span and a reviewed government excerpt. Tests cover changed, missing and expired evidence.
3. The gate can correct a confirmed conflict and check the revision again. In the four-decision original development pilot, one genuine English response and one authored control were repaired. The other two decisions were REVIEW.
4. The investigation engine reproduces stored modeled traces offline. In this audit, 178 of 178 trace-bearing decision files matched. Four additional decision files contained no modeled trace. This measures reproducibility of the bounded model.
5. The independent runner preserves original and delivered answers and provides blind forms for two reviewers plus adjudication. The two pilot reports have 144 pending fields across 16 review items. The accessibility pilot observed two pairs and zero eligible paired gaps.

## Findings and boundaries

See [the workflow audit](WORKFLOW-EXTENSIBILITY.md), [source and reliability analysis](RELIABILITY.md) and [independent study status](../evaluation/v1/status.json). Wrong-service acceptance is an authored engineering finding. Independent human accuracy, unsafe-risk reduction, an accessibility advantage and real citizen adoption are unmeasured. Hindi and Hinglish equivalents await native review. Feasible modeled actions do not prove real-world service availability.

## Verification procedure

Use the exact lockfiles and Windows installation commands in the README. This audit used a fresh Git clone, Python 3.12, a new virtual environment and npm ci. Existing local Chrome and the original llama.cpp archive and Qwen GGUF were reused. Both cached files matched the installer SHA-256 pins. Start the server after the frontend build, using a single worker. The audit used 127.0.0.1:8027 and the local model on port 8091.

- Run `python -m pytest -q` inside the virtual environment. The full suite covers source drift, redirect rejection, stale evidence, provider status and transport errors, malformed extraction, unrecognized advice, capped runs, interrupted calls, idempotent writes and revision failures.
- Set `$env:CRASH_TEST_URL='http://127.0.0.1:8027'` and run `npm.cmd --prefix frontend test -- --reporter=list`. This suite creates synthetic local decisions. Use isolated storage.
- For offline replay, run `scripts/replay.py` against each folder in [the replay ledger](../evidence/release-audit/replay.json). The audit also checked the presence of modeled data in each exported D-*.json.
- Optional OpenRouter development smoke instructions are in [the provider runbook](V3-RUNBOOK.md). Fresh cloud execution requires local credentials and an explicit cost cap. Historical live cloud runs exist under evidence/reliability/live and evidence/v3/openrouter. Fixture-based cloud-adapter tests cover error handling. Neither counts as a fresh paid release run.

## Privacy and distribution

The audit inspected tracked paths, SQLite headers and selected credential and identifier patterns. The text identifier matches were in authored input-validation tests. Public project attribution is present. Automated checks cannot establish the absence of all personal information in free text, images or Git author metadata. See the [working tree scan](../evidence/release-audit/scan.json) and [reachable Git object scan](../evidence/release-audit/history.json). Shared local history has no per-user isolation. The supplied startup commands bind to loopback. Public hosting requires separate hardening and review.

The [inventory](../evidence/release-audit/dependency-inventory.json) records metadata for pinned Python distributions and all npm lock entries including optional platform packages. For redistribution retain applicable attribution, copyright, license and NOTICE files. Review the conditions of MPL-covered files, including source availability when shipping covered binaries. The model archive, llama.cpp and official-source excerpts have their own terms. A project license applies to the author's original contribution. A binary distribution would require its own notice and payload review. See the [MIT text](https://opensource.org/license/mit), [Apache license](https://www.apache.org/licenses/LICENSE-2.0) and [Mozilla distribution FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/).
