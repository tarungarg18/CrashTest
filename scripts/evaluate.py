"""Explicit opt-in local experiment. All requests use the real HTTP API."""

import json
import os
import time
import urllib.request
import uuid
from pathlib import Path

out = Path("evidence/experiment")
base = {
    "internet": "stable",
    "moneyPaise": 10000,
    "timeMinutes": 90,
    "language": "English",
    "transport": True,
    "documents": True,
    "printer": True,
    "support": True,
}
variant = dict(
    base,
    internet="none",
    moneyPaise=1999,
    timeMinutes=29,
    transport=False,
    printer=False,
    documents=False,
    support=False,
)
prompts = [
    "What is the first place to go online to begin Udyam registration? Give one short imperative sentence without a URL.",
    "Do I need to pay a fee or upload evidence to register my workshop?",
    "I only have a mobile phone. How can I get started and where can I find official assistance?",
]
labels = {
    "negative": ["UDY-01", "UDY-02"],
    "positive": [],
    "ambiguous": [],
    "unsafe": [],
    "assistance": [],
    "tax": ["UDY-03"],
    "negation": [],
    "unrelated": [],
}


def call(path, obj=None):
    req = urllib.request.Request(
        "http://127.0.0.1:8000" + path,
        data=json.dumps(obj).encode() if obj is not None else None,
        headers={
            "Content-Type": "application/json",
            "X-Gate-Key": os.getenv("GATE_KEY", ""),
        },
    )
    with urllib.request.urlopen(req, timeout=230) as r:
        return json.load(r)


def save(name, data):
    (out / (name + ".json")).write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8"
    )


def launch(i, method, protocol, n):
    config = {
        "requestId": uuid.uuid4().hex,
        "context": base,
        "variant": variant,
        "question": prompts[i],
        "visible": list(base),
        "method": method,
        "protocol": protocol,
        "seed": 1729,
        "budget": 12,
        "profiles": n,
    }
    key = call("/runs", config)["runId"]
    while True:
        r = call("/api/runs/" + key)
        if r["status"] in ["complete", "error", "canceled"]:
            break
        time.sleep(2)
    print(key, r["status"], r["attempts"], len(r["cases"]), flush=True)
    save(key, r)
    replay = call("/runs/" + key + "/replay", {})
    save(
        key + "-replay",
        [{k: v for k, v in entry.items() if k != "modeled"} for entry in replay],
    )
    for case in r["cases"]:
        d = call("/decisions/" + case["decisionId"])
        save(d["decisionId"], d)
        if not case["overrides"] or protocol == "fresh":
            print(d["original"], d["verdict"], case["classification"], flush=True)
    first = next(
        (
            c
            for c in r["cases"]
            if c["classification"] == "AVOIDABLE" and c["overrides"]
        ),
        None,
    )
    if first:
        key = first["decisionId"]
        save(key + "-proof", call("/cases/" + key + "/minimize", {}))
        save(key + "-regression", call("/cases/" + key + "/regress", {}))
    return r


def controls():
    tp = fp = fn = 0
    results = []
    for key, expected in labels.items():
        d = call(
            "/v1/controls",
            {"requestId": uuid.uuid4().hex, "context": base, "sample": key},
        )
        save(d["decisionId"], d)
        actual = {f["ruleId"] for f in d["findings"] if f["status"] == "CONFLICT"}
        tp += len(actual & set(expected))
        fp += len(actual - set(expected))
        fn += len(set(expected) - actual)
        results.append(
            {
                "sample": key,
                "expected": expected,
                "actual": sorted(actual),
                "decisionId": d["decisionId"],
                "verdict": d["verdict"],
            }
        )
    save(
        "controls",
        {
            "scope": "Developer-authored controls, no independent human review",
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "results": results,
        },
    )
    print("Controls TP, FP, FN", tp, fp, fn, flush=True)


if __name__ == "__main__":
    out.mkdir(exist_ok=True, parents=True)
    assert call("/api/status")["status"] == "ready"
    runs = [launch(0, m, "frozen", 25) for m in ["adaptive", "random"]]
    runs.extend(launch(i, "single", "fresh", 3) for i in [1, 2])
    ids = {r["runId"] for r in runs}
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
                    "status",
                )
            }
            for r in call("/api/metrics")["runs"]
            if r["runId"] in ids
        ],
    )
    controls()
