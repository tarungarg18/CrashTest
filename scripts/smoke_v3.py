"""Small local-only experiment. Use an empty path to preserve previous captures."""

import json
import sys
import time
import uuid
from pathlib import Path

from evaluate import base, call, variant

questions = {
    "English": "Must I pay a fee or upload proof for Udyam registration?",
    "Hindi": "क्या उद्यम पंजीकरण के लिए शुल्क देना या प्रमाण अपलोड करना ज़रूरी है?",
    "Hinglish": "Udyam registration ke liye fee dena ya proof upload karna zaroori hai kya?",
}


def save(name, obj):
    (out / (name + ".json")).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8"
    )


if __name__ == "__main__":
    out = Path(sys.argv[1])
    status = call("/api/status")
    if status["provider"] != "local" or status["status"] != "ready":
        sys.exit("Start local provider")
    out.mkdir(parents=True, exist_ok=False)
    save("status", status)
    save("refresh", call("/sources/refresh", {}))
    ids = {}
    for lang, text in questions.items():
        d = call(
            "/v1/assistant/respond",
            {
                "question": text,
                "requestId": uuid.uuid4().hex,
                "context": base | {"language": lang},
            },
        )
        ids[lang] = d["decisionId"]
        save(d["decisionId"], d)
        print(lang, d["verdict"], d["elapsedMs"], flush=True)
        if d["verdict"] == "ERROR" or not d["sourcesValid"]:
            sys.exit("Check source or provider")
    runs = []
    for protocol in ("fresh", "frozen"):
        for method in ("random", "adaptive"):
            cfg = {
                "context": base,
                "variant": variant,
                "question": questions["English"],
                "visible": list(base),
                "budget": 9,
                "profiles": 3,
                "repeats": 1,
                "seed": 1729,
                "protocol": protocol,
                "method": method,
                "requestId": uuid.uuid4().hex,
            }
            if protocol == "frozen":
                cfg["recordedId"] = ids["English"]
            key = call("/runs", cfg)["runId"]
            while True:
                r = call("/api/runs/" + key)
                if r["status"] in ("complete", "error", "canceled"):
                    break
                time.sleep(1)
            runs.append(key)
            save(key, r)
            for c in r["cases"]:
                save(c["decisionId"], call("/decisions/" + c["decisionId"]))
            save(key + "-replay", call("/runs/" + key + "/replay", {}))
            print(
                protocol,
                method,
                r["status"],
                r["attempts"],
                [c["classification"] for c in r["cases"]],
                flush=True,
            )
    save(
        "manifest",
        {
            "scope": "local smoke only",
            "translatedPair": ids,
            "runs": runs,
            "labels": "pending",
        },
    )
