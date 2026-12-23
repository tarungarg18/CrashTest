"""Repeated fresh trial with a fixed prompt and identical profile/call caps."""

import json
import time
import uuid
from pathlib import Path

from evaluate import base, call, variant

OUT = Path("evidence/fresh")
QUESTION = "For a new micro business in India, which official place should I use first for Udyam? Give just the first step in one brief sentence."


def save(key, obj):
    (OUT / (key + ".json")).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
    )


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    ids = []
    for method in ("adaptive", "random"):
        config = {
            "requestId": uuid.uuid4().hex,
            "context": base,
            "variant": variant,
            "question": QUESTION,
            "visible": list(base),
            "method": method,
            "protocol": "fresh",
            "seed": 3109,
            "budget": 36,
            "profiles": 4,
            "repeats": 3,
        }
        key = call("/runs", config)["runId"]
        ids.append(key)
        while True:
            run = call("/api/runs/" + key)
            if run["status"] in ("complete", "error", "canceled"):
                break
            time.sleep(2)
        save(key, run)
        print(key, run["status"], run["attempts"], "provider attempts", flush=True)
        for case in run["cases"]:
            decision = call("/decisions/" + case["decisionId"])
            save(case["decisionId"], decision)
            print(
                case["trial"], case["classification"], decision["verdict"], flush=True
            )
    save(
        "metrics",
        [
            {
                k: r[k]
                for k in (
                    "runId",
                    "config",
                    "model",
                    "stats",
                    "attempts",
                    "cacheHits",
                    "responseHashes",
                    "status",
                )
            }
            for r in call("/api/metrics")["runs"]
            if r["runId"] in ids
        ],
    )


if __name__ == "__main__":
    main()
