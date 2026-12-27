# Revised held evaluation

The v1 fingerprint is superseded for this verifier. Read freeze.json and docs/BOUNDARY-CORRECTION.md. The proposed aggregate cap is USD 6.46, with a quoted ceiling of USD 6.459960320 and at most 183 calls. No approval is recorded.

After explicit approval, configure the same model settings and local credentials as evaluation/v1/README.md. Use this new fingerprint.

0e1bd964a8de31a538c893f770881dffcbe4fdea6c2519c112d4efcaa4fc347a

Command after approval

    .venv/Scripts/python.exe scripts/benchmark_v3.py run held data/independent-v2 70 --dataset combined --cap-usd 6.46 --frozen evaluation/v2/freeze.json --approve 0e1bd964a8de31a538c893f770881dffcbe4fdea6c2519c112d4efcaa4fc347a

Use the existing independent review procedure with data/independent-v2 and a fresh reviewer directory.
