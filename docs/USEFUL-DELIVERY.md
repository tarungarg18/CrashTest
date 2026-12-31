# Reliability correction and separately checked limited guidance

This development revision continues from 2b08209 / ghci-2027-rc.2. The v3 held run, freeze, raw available artifacts, checkpoints, forms and release tag remain unchanged. A detached checkout in tmp/frozen-rc2 preserves its executable scorer. No v3 held answers were used for tuning. All development inputs come from an explicit allowlist plus new authored controls.

## Development evidence and root causes

The reproducible audit covers 14 archived model records, one archived authored control and 22 new authored controls. Archived records can share wording and families; these are not 37 independent observations. Rechecks use the same genuinely fetched, matching official observations, and deterministic compilation with zero new model calls. Human judgments are absent.

| Observed signal | Before | Revised | Example and interpretation |
| --- | ---: | ---: | --- |
| Unsupported question scope | 12 | 7 | An explicit Udyam website question with a recognized request for a short answer was rejected by inconsistent normalization. Unrelated and mixed services still abstain. |
| Source-linked candidate conflict | 11 | 11 | Archived fee and document-upload errors remain detected. These counts are detector observations, not independent human precision. |
| Unrecognized wording | 18 | 15 | Three authored whole-clause equivalents now map to approved facts/actions. Other unknown wording remains unresolved. |
| Incomplete question coverage | 11 | 8 | Missing required fee/upload claims or requested route actions remain visible. Canonical fallback guidance has a separate assessment. |
| Unresolved content | 25 | 21 | Extra claims such as guaranteed approval, unsupported local offices and application instructions still prevent full verification. |
| Route feasibility unresolved | 14 | 13 | Offline portal advice, unconfirmed assistance and insufficient resources remain blocked or unknown. |
| Language validation pending | 4 | 4 | Hindi/Hinglish authorization is not activated. |
| Incomplete target response | 2 | 2 | Recorded truncation remains a review reason; it is not interpreted as a completed route. |
| Extraction, source, correction, provider or adapter failures | 0 in this allowlist | 0 in this allowlist | Dedicated fault regressions exercise these paths. The absence of such records in this small development sample does not establish operational reliability. |

Signals overlap. Unrecognized wording is not automatically a false positive or a correct paraphrase. The source-equivalent positive examples are explicitly authored development controls. Independent review is needed to judge other clauses.

The existing structured extractor proposes labels. Its label does not authorize a claim. Whole-clause recognition, exact evidence spans, allowlisted rules/actions and workflow binding remain decisive. This intentionally limits coverage. The three new bounded statements concern no registration fee, no document upload requirement, and the official starting portal. Negated, qualified and appended instructions cannot inherit a match.

The question binder now shares the same normalization as scope classification. It consumes the entire supported question, including only approved formatting requests. It recognizes the specific bounded development question constructions for an official starting website and in-person help under stated time. Arbitrary unknown tails, mixed-service requests and unsupported languages are not accepted from keywords or model confidence.

## Actual before/after behavior

| Population | Before | Revised whole-answer outcomes | Separate delivery assessment |
| --- | --- | --- | --- |
| 14 archived model records | 12 REVIEW, 2 REPAIRED | 12 REVIEW, 2 REPAIRED | 6 PARTIAL, 6 WITHHELD, 2 COMPLETE |
| 23 authored controls | 17 REVIEW, 4 REPAIRED, 2 PASS | 13 REVIEW, 4 REPAIRED, 6 PASS | 7 PARTIAL, 6 WITHHELD, 10 COMPLETE |

The four additional PASS decisions are authored positive cases: three whole-clause equivalents and a formatting request. No additional archived model answer became fully verified. Six archived REVIEW records now have explicit separately verified guidance. Some already had source-backed fallback text or a verified limited alternative. This is not six new correct model answers or six independently measured usefulness successes.

See evidence/useful-delivery-v1/final-recheck.json for the exact inputs, original unknowns, findings, proofs, source hashes and outputs. Historical input files were not modified. Initial intermediate reports and test failures are retained separately.

The 14 archived records contain 12 distinct question/context/text identities. The new blinded development packet deduplicates all raw and delivered texts to 60 review items / 540 fields. All fields are pending. The whole selected corpus is conservatively clustered as one related development unit for intervals, rather than treating repeated or related responses as independent evidence. This packet can be reviewed now without paid inference.

## Delivery contract

The existing verdict still assesses the complete reply and correction. New originalVerdict separately records PASS, REVIEW or ERROR for the original. A successful repair has originalVerdict REVIEW and verdict REPAIRED.

The additive delivery object has COMPLETE, PARTIAL or WITHHELD status, completeQuestion, verified statements, checks, source evidence, original unresolved issues and a reason. A PARTIAL answer never changes REVIEW to PASS. It always states that the complete reply remains unverified, even when a relevant canonical fact can be supplied separately.

Limited facts are restricted to the fee and upload requirements actually requested by an accepted question. A limited starting route requires a verified oracle witness, independently recompiled approved wording and successful execution under the same resources. Confirmed assistance, transport, hypothetical travel resources, connectivity and other conservative checks remain required. No arbitrary snippet from the original answer is treated as safe.

Every limited statement is recompiled and checked against the same workflow registry and current source observations. Source failure or expiry at the delivery boundary withholds the statements. Missing question relevance, unsupported services, ambiguous pasted replies and provisional languages cannot obtain separately verified guidance. The external reply is preserved while a neutral limitation replaces unrelated generic fallback facts. Tax applicability is not generalized into a new limited-answer policy.

The UI and downloads label partial guidance separately, show the original and whole-reply verdicts, and retain unresolved issues. The scorer's full checked-delivery coverage remains unchanged. Additional partial-delivery counts and independently reviewed partial-safety/usefulness measures are separate; absent human judgments remain pending.

## Provider diagnostics

New call metadata distinguishes HTTP failures, timeout/connection errors, invalid JSON/envelopes, invalid text, identifier-pattern rejection and unfinished structured output. Reported usage is retained before an output is withheld. The privacy check remains conservative and can reject number patterns that are not proven personal information. Rejected raw text is not saved. No historical withheld answer is reconstructed, and no claim is made about the exact rejection reason of old records.

Invalid extraction mappings remain REVIEW even when deterministic recognition finds a known fact. A separate canonical fact may be checked independently; it does not certify the failed original extraction. Fault tests use authored transports, never invented live failures.

## Experiments and review

The existing four-arm declaration and original USD 0.74 quote are preserved. scripts/comparison_run.py implements explicit preflight, frozen approval, aggregate reservations, write-ahead journals, checkpoint/resume, uncertainty quarantine, duplicate prevention, actual usage, preserved failures, blind forms and real review import. The final configuration is evaluation/comparison-dev-v1-freeze-2.json. The earlier request was superseded by final development-only safety fixes. The approved v3 ceiling does not authorize this new run.

The separate model-quality design is docs/MODEL-QUALITY-DEV-v1.md. Public metadata is captured in model-catalog.json; the final quote is model-quality-plan-final.json. Defaults stay unchanged. No stronger-model quality or paid inference result exists. Its execution adapter is still future work after design approval.

The new candidate evaluation is separately sealed in evaluation/useful-delivery-v2, with private data/new-validation-v1/cases.json. It contains six proposed genuine questions and six authored controls in six contrast families, and is unexecuted. It was authored after development, not independently authored. External review of authorship, semantic family separation and applicability is required before calling it an independent unseen benchmark. The earlier unexecuted freeze remains marked superseded; no results were rewritten. See docs/USEFUL-DELIVERY-RUNBOOK.md for approved-run and old/new replay commands.

Two human reviewers and a separate adjudicator remain necessary. Subset review must disclose its predeclared selection method, resolved fields, items and eligible denominators. LLM predictions never supply truth labels. The current revision has no independent accuracy, false-positive, useful-delivery or superiority estimate. Native-language validation, real citizen outcomes and public deployment remain outside the demonstrated scope.
