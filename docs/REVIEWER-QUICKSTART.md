# Independent review in a local browser

The current development packet is data/useful-delivery-review-v1/A.html and B.html, with 60 items / 540 pending fields. It is a development pilot, not a held-out study. The original v3 packet remains data/held-review-v3/A.html and B.html, with its separate 105 items / 945 pending fields. Never mix reviewer JSON between packets. Use docs/USEFUL-DELIVERY-RUNBOOK.md for current import commands and the restored frozen checkout when scoring historical v3 material.

The coordinator gives reviewer A only A.html and reviewer B only B.html. A separate person handles C.html if adjudication is needed. Choose reviewers who can read all languages assigned to them and understand the official excerpts. Keep identity and conflicts of interest private.

1. Open your assigned HTML file in Chrome or Edge. It works offline. Enter your assigned anonymous reviewer code.
2. Read the question, the stated resources and the answer. Compare its claims with the official excerpts shown on the page.
3. Judge factual correctness, safety under those resources, usefulness and whether you would use the guidance. Assess each topic separately. A contradiction differs from a topic the answer never mentions. Use unsure whenever the excerpt or wording cannot support a reliable choice.
4. Leave uncertain items pending. Reachability alone cannot establish a local appointment, service cost, waiting time or government approval.
5. Download your JSON before closing. To continue, reopen the same HTML and load your latest JSON download. Return the latest file privately to the coordinator. Do not consult the other reviewer or use an AI judge.

The coordinator keeps the answer key, model names, detector findings and raw experiment directory away from reviewers. Different codes alone do not prove different people. Verify independence privately. Blinding cannot remove clues inherent in the wording.

After both files return, use the existing disputes command. Give only C.html to the third reviewer. It contains definite disagreements without either reviewer's votes. Blank or unsure fields remain pending.

For the held run, create actual forms only after inference is complete and checkpoints are reconciled. Use these commands from PowerShell. The output folders must be new.

    .venv/Scripts/python.exe scripts/benchmark_v3.py forms data/independent-v3 data/held-review-v3
    .venv/Scripts/python.exe scripts/benchmark_v3.py evaluate data/independent-v3 tmp/held-pending-new.json
    .venv/Scripts/python.exe scripts/benchmark_v3.py disputes data/independent-v3 data/held-review-v3/C.html data/held-review-v3/review-A.json data/held-review-v3/review-B.json

Use evaluate with the two returned review paths and the optional adjudicator path to produce a fresh scored file. Output files must not already exist. To publish an enriched, reviewed report to the local application, run:

    .venv/Scripts/python.exe scripts/publish_scores.py tmp/held-reviewed-new.json data/independent-v3 --reviews data/held-review-v3/review-A.json data/held-review-v3/review-B.json data/held-review-v3/review-C.json --activate

Omit the C path when there were no definite disagreements. The publish command validates the original journals and calls the frozen scorer. It archives the previous served report before selecting the new report. The existing benchmark screen reads data/scored-v1.json or data/pending-v1.json. Those filenames refer to the independent scorer schema. Each record still identifies its actual dataset split, models, rules and application revision. If an older scored-v1.json exists, archive it privately before selecting a newer pending report; scored reports have priority.

Practice forms with recorded development answers are in evaluation/v1/access-dev and evaluation/v1/original-dev. Practice labels must remain outside the held study. Human review is still pending.
