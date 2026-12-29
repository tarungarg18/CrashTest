"""Offline paired verifier rechecks of only the new sealed study, never the v3 held run."""

import argparse
import json
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("folder", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--backend-root", type=Path, required=True)
a = p.parse_args()
sys.path.insert(0, str(a.backend_root.resolve()))
from backend import config, gate, sources
from backend.models import Advice, Question

m = json.loads((a.folder / "manifest.json").read_text(encoding="utf8"))
if m["identity"]["dataset"] != "useful-delivery-validation-1":
    raise ValueError("Only the new sealed dataset is allowed")
rows = json.loads((a.folder / "sources.json").read_text(encoding="utf8"))
if not sources.current(rows):
    raise ValueError(
        "Saved shared observations expired; do not replace their timestamps"
    )
records = []
for path in sorted(a.folder.glob("D-*.json")):
    d = json.loads(path.read_text(encoding="utf8"))
    c = d["benchmark"]
    if not d.get("original"):
        continue
    if m["caseHashes"].get(c["id"]) != config.digest(c):
        raise ValueError("Case changed")
    params = {
        "requestId": "paired-recheck",
        "context": d.get("declaredContext", d["context"]),
        "workflowId": d["workflowId"],
    }
    req = (
        Question(question=d["question"], **params)
        if d["question"]
        else Advice(advice=d["original"], **params)
    )
    r = gate.decide(
        req,
        "recorded_recheck",
        raw=d["original"],
        rows=rows,
        live_compile=False,
        recorded_incomplete=bool(d.get("compiled", {}).get("truncated")),
    )
    r["model"] = d.get("model")
    records.append(
        {
            "parentId": d["decisionId"],
            "parentOrigin": d["origin"],
            "benchmark": c,
            "recheck": r,
        }
    )
with a.out.open("x", encoding="utf8") as f:
    json.dump(
        {
            "backendRevision": config.revision(),
            "newProviderCalls": 0,
            "protocol": "Shared raw text, context and observations; deterministic compilers, no regeneration",
            "records": records,
        },
        f,
        indent=2,
    )
print(len(records), "offline paired rechecks")
