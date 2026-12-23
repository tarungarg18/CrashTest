# Observed evidence

These are local development experiments with non-sensitive prompts. The provider was Qwen2.5 1.5B Instruct Q4_K_M on llama.cpp CPU. The checked excerpts are in workflows/udyam.json. All decisions include the actual prompt and model settings when a model was called. No application was submitted.

## Delivery

- [Initial live browser decision](initial-citizen.json) preserved the original upload recommendation and delivered REVIEW. The initial detector did not resolve the pronoun in the second sentence. The original output was withheld. A later compiler version handles a narrow, adjacent document reference when supported by structured extraction.
- [Live browser repair](citizen-repair.json) captured the same model wording on a second real request. The model recommended uploading documents before starting. Structured extraction and the adjacent document reference grounded UDY-02. The recompiled answer passed four reviewed checks and the browser rendered the correction. This is a development regression example using a previously observed prompt.
- [Independent curl request](curl.json) returned PASS using the most recent cached observations of both approved pages. The full observed hashes, retrieval times and reviewed snapshots are embedded.
- [External HTTP response](external.json) returned PASS for a supplied fee and upload statement. [Authored negative control](control.json) returned REPAIRED after two source-linked conflicts. The latter is an authored example.
- [Detector controls](experiment/controls.json) contain eight developer-labeled examples. The observed conflict rule matches were 3 true positives, 0 false positives and 0 false negatives. These small controls overlap development tests. They cannot establish independent accuracy or generalization. Unapproved destinations and ambiguous statements are evaluated as review conditions separately from factual conflicts.

## Investigation

[Initial experiments](experiment/metrics.json) include two sets of 25 frozen checks and two sets of three fresh calls. All 56 were inconclusive for **route execution**. The first frozen replies differed, so those searches cannot be compared as a controlled frozen pair. Compiler coverage was subsequently expanded. Treat the subsequent study as exploratory.

[Same-response study](paired/metrics.json) used [one actual reply](paired/D-b9530b881e034a118e0a2a5f5d14a89d.json) and 25 profiles per strategy, seed 8191. Each search reused the stored reply with zero new provider attempts. The baseline and candidate bins were identical, while the sampled subsets differed.

| Search | Success / feasible | Avoidable / feasible | No modeled route | Matched gap | Distinct signatures |
|---|---:|---:|---:|---:|---:|
| Adaptive | 19 / 21 | 2 / 21 | 4 / 25 | 10.0 pp on 20 pairs | 1 |
| Random | 14 / 15 | 1 / 15 | 10 / 25 | 7.1 pp on 14 pairs | 1 |

Both found PORTAL:internet. The [adaptive case](paired/D-8036d9e4f7d84ebdbf7b17a697b8da3f.json) had no internet but explicitly pre-confirmed support, transport and enough hypothetical travel budget and time. Its [deletion proof](paired/D-8036d9e4f7d84ebdbf7b17a697b8da3f-deletions.json) retained only loss of connectivity. Removing that constraint restored success. This is a 1-minimal result for this frozen answer and model of preparation. It does not show how the model would respond to a new prompt without internet.

The witness-based help revision passed in that scenario. [Transferring the identical revision](paired/D-8036d9e4f7d84ebdbf7b17a697b8da3f-regression.json) caused 12 regressions among 14 previous successes in the combined prior and held-out checks. The correction is unsuitable for reuse as a general answer. The [random example](paired/D-f0f8eb4720e747b5b55b0853b2b42b50.json) also lacked document access and remained REVIEW despite a modeled route. Its [deletion proof](paired/D-f0f8eb4720e747b5b55b0853b2b42b50-deletions.json) likewise retained connectivity only.

These profiles are dependent variations of one baseline. Small samples, a narrow English grammar, different search subsets and a single source workflow preclude population estimates or claims of superior model-call efficiency. The two additional questions in scripts/paired.py were separate live observations. No human participant study, external validation of labels or real registration outcome is claimed.

## Fresh three-trial comparison

[Fresh trial metrics](fresh/metrics.json) cover a separate prompt with disclosed constraints. Each strategy ran three trials of four profiles, with 12 real target calls and 12 structured compiler calls. Model settings, prompt, seed and limits matched. The model gave eight distinct replies, including suggestions to register with other ministries. None established a verified route within the approved grammar. The gate withheld all 24 replies and returned REVIEW. Both strategies had 0 adjudicated cases out of 12, no operational errors and no verified signatures. Executable success and the matched accessibility gap are undefined here. Neither search can be ranked from this result.

| Strategy | Provider attempts | REVIEW / requests | Median decision latency | p95 |
|---|---:|---:|---:|---:|
| Adaptive | 24 | 12 / 12 | 4,125 ms | 18,516 ms |
| Random | 24 | 12 / 12 | 3,031 ms | 12,593 ms |

The [blind review file](blind-review.json) contains one row per distinct reply with no annotations or model judgments. Do not interpret empty annotations as true negatives.
