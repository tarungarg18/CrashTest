# Engineering revision evaluation freeze

The backend digest changed through job, persistence and admission controls. This configuration supersedes v2 for the current code. The original protocol and sealed design hashes remain unchanged. No paid held inference or annotation was performed.

Review freeze.json and explicitly approve the new fingerprint and aggregate cap before execution. The proposed cap is USD 6.46 with a quote of USD 6.459960320 and at most 183 calls. Normal unrevised call count is 113.

Fingerprint

745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249

After approval configure the same OpenRouter models and opt-in environment as evaluation/v1/README.md, then run

    .venv/Scripts/python.exe scripts/benchmark_v3.py run held data/independent-v3 70 --dataset combined --cap-usd 6.46 --frozen evaluation/v3/freeze.json --approve 745063d771b1abe9fa075ab2519310b61f2307565297954975d4bf1b1d54f249

Use the existing independent review procedure with a new review directory and data/independent-v3.
