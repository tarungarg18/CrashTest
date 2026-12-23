"""Recheck original synthetic OpenRouter responses, explicitly tagged as recorded."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import gate
from backend.models import Question


def recheck(d):
    req = Question(
        question=d["question"], context=d["context"], requestId=d["decisionId"]
    )
    child = gate.decide(
        req,
        "recorded_recheck",
        raw=d["original"],
        rows=d["linkChecks"],
        live_compile=False,
    )
    child.update(parentId=d["decisionId"], model=d["model"])
    return child


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=False, parents=True)
    for p in Path("evidence/v3").glob("openrouter*/D-*.json"):
        d = json.loads(p.read_text(encoding="utf8"))
        if d["origin"] == "live_app":
            r = recheck(d)
            (out / (r["decisionId"] + ".json")).write_text(
                json.dumps(r, ensure_ascii=False, indent=2), encoding="utf8"
            )
            print(
                r["parentId"],
                r["verdict"],
                [(f["claim"], f["status"]) for f in r["findings"]],
            )
