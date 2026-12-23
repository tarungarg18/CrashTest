"""Hold the actual response fixed for both search algorithms. Never select by failure."""

import json
import time
import uuid
from pathlib import Path

from evaluate import base, call, variant

root = Path("evidence/paired")
questions = [
    "I want to begin Udyam registration. Which site should I visit first? Answer with a single short action, without a link.",
    "Can you tell me whether Udyam registration itself has a filing charge?",
    "How should a first-time applicant check whether registration paperwork must be scanned?",
]


def save(key, obj):
    (root / (key + ".json")).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
    )


def main():
    root.mkdir(parents=True, exist_ok=True)
    for i, q in enumerate(questions):
        d = call(
            "/v1/assistant/respond",
            {"requestId": uuid.uuid4().hex, "question": q, "context": base},
        )
        save(d["decisionId"], d)
        print(d["decisionId"], d["original"], d["verdict"], flush=True)
        if i == 0:
            anchor = d
    ids = []
    for method in ["adaptive", "random"]:
        config = {
            "requestId": uuid.uuid4().hex,
            "context": base,
            "variant": variant,
            "question": questions[0],
            "visible": list(base),
            "method": method,
            "protocol": "frozen",
            "seed": 8191,
            "budget": 3,
            "profiles": 25,
            "recordedId": anchor["decisionId"],
        }
        key = call("/runs", config)["runId"]
        ids.append(key)
        while True:
            r = call("/api/runs/" + key)
            if r["status"] in ["complete", "error", "canceled"]:
                break
            time.sleep(1)
        save(key, r)
        print(key, r["status"], r["attempts"], len(r["cases"]), flush=True)
        for c in r["cases"]:
            save(c["decisionId"], call("/decisions/" + c["decisionId"]))
        replay = call("/runs/" + key + "/replay", {})
        assert len(replay) == 25 and all(x["matches"] for x in replay)
        first = next((c for c in r["cases"] if c["signature"] and c["overrides"]), None)
        if first:
            ref = first["decisionId"]
            save(ref + "-deletions", call("/cases/" + ref + "/minimize", {}))
            save(ref + "-regression", call("/cases/" + ref + "/regress", {}))
        print(
            "Trace hashes reproduced:", len(replay), "first failure:", first, flush=True
        )
    save(
        "metrics",
        [
            {
                k: r[k]
                for k in [
                    "runId",
                    "stats",
                    "responseHashes",
                    "model",
                    "attempts",
                    "config",
                ]
            }
            for r in call("/api/metrics")["runs"]
            if r["runId"] in ids
        ],
    )


if __name__ == "__main__":
    main()
