# Source-review corrections

Work continues on `reliability/useful-delivery-v1` from e0ea78c. Historical releases, the completed v3 experiment and its original configuration remain historical evidence. No held output or sealed candidate question was used for verifier tuning. No paid inference was executed for this revision.

## Reproduced defects and corrections

| Defect | Observed development behavior | Correction and evidence |
| --- | --- | --- |
| Resource statement discarded during intent normalization | An explicitly offline question with a stable selected profile returned PASS/SUCCESS. Limited/stable also returned PASS. | `backend/constraints.py` preserves original text and exact resource spans, normalized intent, declared profile, effective profile and conflicts. Every gate stage receives effective connectivity. Both conflicting controls now return REVIEW, with none/limited connectivity respectively. The consistent online control still passes. See constraints-before.json and constraints-after.json. |
| Portal action depended mainly on scope | Old citizen controls exposed a portal action without proving it was a feasible recommended step. | API-owned actionPolicy separates RECOMMENDED, CONDITIONAL_REFERENCE and HIDDEN. Recommendations require a relevant independently checked portal step, current evidence, usable connectivity and no unresolved resource conflict. Facts alone do not justify a recommendation. |
| Legacy fallback and checklist could overstate delivery | Review/error results could retain generic actionable preparation text. | WITHHELD clears the checklist; unavailable evidence produces a neutral answer. Copy/download use API exportText. Checked offline information is saveable; withheld results export a review summary. Legitimate official references remain explicitly conditional. |
| Development and comparison publication collided | Both publishers targeted comparison-scored-v1.json. | Separate versioned destinations for held, development, comparison, candidate and model-quality studies; legacy reports are classified by content. Committed fallback reports work without private data. |
| Scoring membership used only study arm | Future mixed model/language/revision populations could be pooled incorrectly. | One exact cohort identity is shared by primary scoring, delivery enrichment and comparison reporting. Tests deliberately vary language, extractor and revision under the same arm. |
| Usefulness could conceal operational failures or missing labels | Reviewed-completed coverage alone did not describe all attempts. | Separate reviewed-completed, all-completed and all-attempt denominators. Missing completed judgments yield null rates, explicit missing counts and identification bounds. Errors remain operational errors; baseline RAW/BASELINE outputs remain separate from gateway assessments. |

The resource parser is deliberately bounded. It recognizes the declared English resource prefixes and existing accepted slow-connection/workshop wording; this is not a general natural-language resource extractor. Unrecognized questions remain outside the accepted grammar. Mobile-only access is recorded as unmodeled compatibility, blocking route authorization. Hindi/Hinglish delivery still requires independent native-language validation. No claim-equivalence grammar was expanded to fit new failures.

## Evidence and verification

All files below are under `evidence/code-review-v1/` unless otherwise noted.

- `preservation.json`: hashes of 173 preexisting protected configuration, held/candidate and review files. All checked unchanged.
- `constraints-before.json`, `constraints-after.json`, `constraints-release.json`: five exact authored controls with fixture source observations and zero inference. The release replay repeats them at the final frozen backend revision. They are not genuine model failures.
- `source-observations.json`, `source-retry.json`: actual official GET attempts returned HTTP 503. These remain preserved failures. A later genuine local citizen request obtained current matching HTTP 200 observations, preserved in local-smoke/source-recovery.json. Production delivery withholds checked actions during unavailability.
- `development-recheck.json`: 37 allowlisted development rechecks, zero inference, using the identical previously captured observation in evidence/useful-delivery-v1/source-observations.json while it remained within the configured 24-hour window. This is recorded-source replay, not a successful fresh source observation after the HTTP 503.
- The 14 archived genuine model records retain 2 COMPLETE, 6 PARTIAL and 6 WITHHELD; whole-answer outcomes remain 2 REPAIRED / 12 REVIEW. The other 23 records are authored controls. No independent usefulness or accuracy is inferred.
- `development-pending.json`: 60 deduplicated review items, 540 pending fields. Private reviewer forms are data/code-review-v1-review/A.html and B.html. Existing held and older review packets remain intact; label sets must not be transferred between packets without matching their batch IDs.
- `replay.json`: all 183 modeled historical traces match; four legacy exports have no trace. `replay-release.json` also includes the new genuine local citizen decision: all 184 traces match.
- Full backend suite: 248 passed, one existing Starlette/httpx deprecation warning. Production frontend build passed. Final fixture Chrome suite: 29 passed. Genuine local Chrome suite: 13 passed, 16 fixture-only skips. The actual local citizen decision is local-smoke/D-96a2f1f5dab64de08f8a40d5155ecdb5.json: REVIEW/PARTIAL, current matching official observations and two real calls. Browser and clean-checkout receipts are recorded in validation.json and clean-checkout.json.

Independent safety, factual correctness, usefulness, comparative quality and semantic extraction completeness remain pending. No human labels were generated. The existing source review's subjective ratings are not product metrics.

## Separate proposed experiments

The stronger-model executor is implemented in scripts/model_quality_run.py using existing provider selection, journals, reservations and review helpers. It shares eight target generations across sixteen target/extractor evaluations. Authored transport tests verify the accounting, exact selection, no-duplicate resume and blind export. Successful real challenger inference has not been established. Each proposed study requires its own explicit approval; the candidate also requires external review of dataset independence.

The exact new manifests, commands, models, routes and ceilings are in [CODE-REVIEW-RUNBOOK.md](CODE-REVIEW-RUNBOOK.md). The former proposed fingerprints are superseded for execution by this changed verifier/scorer; preserved configurations are not rewritten. The completed rc.2 held results retain their original interpretation. Do not run the sealed dataset against this revision for tuning.
