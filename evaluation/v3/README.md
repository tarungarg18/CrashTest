# Engineering revision evaluation freeze

The backend digest changed through job, persistence and admission controls. This configuration supersedes v2 for the current code. The original protocol and sealed design hashes remain unchanged. The explicitly approved 70-case held run is complete; independent human annotation remains pending. See ../../docs/SCIENTIFIC-RESULTS.md for actual outcomes.

The operator approved freeze.json and a USD 6.46 aggregate cap for this run only. The preflight quote was USD 6.459960320 with at most 183 calls and 113 normal unrevised calls. Actual execution recorded 109 adapter attempts; it did not retry completed errors.

Fingerprint

745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249

The executed command, with the pinned OpenRouter models and opt-in environment from evaluation/v1/README.md, was:

    .venv/Scripts/python.exe scripts/benchmark_v3.py run held data/independent-v3 70 --dataset combined --cap-usd 6.46 --frozen evaluation/v3/freeze.json --approve 745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249

Later invocations added --resume against this same directory and skipped all completed cases. Do not start another paid run under this approval. The ledger reports USD 0.013434811 plus two unknown-cost calls, retained as reservations. This is not a complete actual charge.

The actual forms are data/held-review-v3/A.html and B.html, kept private. Use docs/REVIEWER-QUICKSTART.md from the repository root. To reproduce pending analysis without inference, use a new output file:

    .venv/Scripts/python.exe scripts/benchmark_v3.py evaluate data/independent-v3 tmp/held-pending-new.json
    .venv/Scripts/python.exe scripts/publish_scores.py tmp/held-display-new.json data/independent-v3 --activate
