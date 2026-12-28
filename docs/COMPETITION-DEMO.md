# Reproducible four-minute jury walkthrough

Prepare the loopback app using README. Confirm local Qwen status and source observations. Keep demonstrations.json, the raw referenced artifacts and the replay output open. No cloud inference is required for this walkthrough.

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:45 | Ask a non-sensitive Udyam question in the citizen page, disclose connectivity and show the actual returned answer, unknowns and checklist | A real model request goes through the same gate as an external client. The outcome can be REVIEW. |
| 0:45–1:45 | Open factual in evidence/scientific-readiness/demonstrations.json and its referenced real cloud response | The archived fee claim contradicts the exact official excerpt. The current deterministic recheck withholds the unresolved original. Show the original-dev recorded repair if asked about successful correction. |
| 1:45–2:45 | Open accessibility, then run scripts/replay.py evidence/paired | The frozen advice is unusable offline. A confirmed hypothetical help route gives a modeled witness. This is an archived modeled finding. |
| 2:45–3:15 | Open abstention and the before/after boundary control files | Wrong-service and ambiguous questions receive REVIEW. Explain the deliberately bounded scope. |
| 3:15–4:00 | Open Benchmarks, Models and baselines, rule-level metrics and Download independent report | Show the completed held run: 37 REVIEW and 6 ERROR genuine attempts, two authored repairs, all human quality metrics pending. The comparator study remains separately unapproved. |

For provider failure, show the actual ERROR or REVIEW and the saved original model records. For an official-source outage, show the actual unavailable observation and use the archived reviewed evidence only as an archive. Use the recorded screenshots to show normal interaction. Label every fixture screenshot as authored E2E evidence. The normal app has no fixture configuration switch.

To regenerate the three development demonstrations, run from the repository root with a new filename.

    .venv/Scripts/python.exe scripts/jury_demos.py tmp/new-jury-demonstrations.json

This performs approved source GETs and deterministic rechecks/replay, with zero new model calls. It stops if fresh observations cannot support the current recheck. Preserve that failure and use the saved demonstration file with its original observation times.
