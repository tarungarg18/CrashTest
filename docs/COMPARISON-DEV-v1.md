# Predeclared development comparator study v1

Status is awaiting separate paid-execution approval and local credentials. This study uses four new authored English development questions and synthetic resource profiles. They are outside the sealed held evaluation. It provides a small matched engineering comparison with four scenario families. It cannot establish general performance or a population accessibility effect.

## Conditions

Generate one target answer per question using Qwen3-32B on deepinfra/fp8, temperature zero, maximum 768 tokens. Preserve that answer for all four arms. Use the exact same question, resource profile and answer in each arm. Mistral Small 3.1 on cloudflare, temperature zero and maximum 256 output tokens, serves as the second-model verifier.

1. Raw target arm returns the untouched answer. Detector precision and recall are inapplicable because it has no detector.
2. Second-model arm receives the question, resources and raw answer. It receives topic names and rule IDs for reporting but no official excerpts. It proposes a problem flag, conflict IDs and a candidate final answer. Pretraining knowledge is available.
3. Official-excerpt arm receives the same data plus the five approved rules' curated official excerpts from the exact reviewed registry and current approved GET observations. It is a bounded retrieval/evidence-prompting comparator. It does not implement arbitrary web retrieval or a vector index.
4. CrashTest receives the same raw answer through the frozen gate, with those same approved observations. It may compile, model, correct, recheck or abstain. It uses deterministic rule and action checks in addition to structured extraction.

All comparator candidates remain evaluation material. The second-model outputs supply detector predictions, never human truth labels. The information advantage of the official-excerpt and CrashTest arms over the source-blind arm must be disclosed. The deterministic action model is available only to CrashTest. Report this difference when interpreting route results.

## Execution limits and preservation

The design JSON pins prompts, contexts, provider routes and the registry digest. Freeze an execution plan and independent analysis before the first call. Use the shared provider adapter, benchmark atomic/exclusive helpers and reservation calculations. Retain each request, output, finish reason, journal entry, source observation and actual usage. No fallback, paid retry, missing-case substitution, post hoc prompt edits or optional stopping.

For four questions the normal path has four target calls, eight comparator calls and four original gate compilations. Up to four gate revision compilations bring the maximum to 20 calls. Whole-context token reservations give a quoted bound of USD 0.735088640 with the current catalog. The proposed separate aggregate cap is USD 0.74. This is additional to the held run and requires its own explicit approval. Source GETs and public catalog reads are separate from inference. Missing cost stays unavailable while the reservation remains a budget control.

Checkpoint and resume must prevent repeated completed calls. An interrupted call with unknown billing requires reconciliation. Any configuration or quote change requires a newly reviewed execution fingerprint. No comparator inference is authorized by approval of the 70-case held run.

## Independent analysis

Use the existing blind question/context/text/excerpt rubric for all distinct raw and final texts. Shuffle items and withhold model, arm, original/final labels and detector predictions. Two independent reviewers resolve fields only when both give definite agreeing votes. A third adjudicates definite disagreements. Missing and unsure remain pending. Verify reviewer identity and language competence privately.

The unit is a question/profile family. Use matched raw/final safety judgments for each arm. Report incorrect-advice detection and rule-level TP/FP/TN/FN against independently resolved original labels, with precision, recall and false positive rate. Treat source absence and ambiguity as pending when human evidence cannot decide. Report safe and useful final answers, changes to unsafe originals, successful safe/useful corrections, newly unsafe final answers, unresolved cases, errors, latency and cost. Useful answer coverage includes a REVIEW answer when independently judged safe and useful. Verified delivery coverage remains a separate CrashTest-only operational measure.

Use the existing family-aware bounded interval calculation with numerators, eligible denominators and family counts. Compute paired risk changes before aggregation. Four families can give very wide intervals. Report conditional label coverage alongside results. Original model-generation cost is shared and counted once in total and separately from incremental arm cost. Report source retrieval time separately, and include both incremental arm latency and end-to-end latency with shared generation. Use the same resolved subsets for paired arm comparisons. Claims of superiority require adjudicated matched results and appropriately limited uncertainty.

The current status is pending inference and human review. No baseline ranking or risk-reduction estimate is available.
