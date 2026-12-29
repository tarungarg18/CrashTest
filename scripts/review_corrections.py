"""Replay the exact authored source-review controls, without inference or live claims."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import compiler, config, gate, sources
from backend.models import Question


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    root = config.ROOT / "evidence/code-review-v1"
    before = json.loads((root / "constraints-before.json").read_text(encoding="utf8"))
    rows = [
        dict(s, state="current", mode="fixture", observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    results = []
    for c in before["cases"]:
        d = gate.decide(
            Question(
                question=c["question"],
                context=c["declaredContext"],
                requestId="review-controls",
            ),
            "authored_control",
            raw=compiler.VISIT,
            rows=rows,
            live_compile=False,
        )
        results.append(
            {
                "case": c["case"],
                "beforeVerdict": c["verdict"],
                "beforeContext": c["context"],
                "decision": d,
            }
        )
    report = {
        "origin": before["origin"],
        "backendRevision": config.revision(),
        "beforeArtifact": "evidence/code-review-v1/constraints-before.json",
        "providerCalls": 0,
        "cases": results,
    }
    with args.out.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
    print(
        [
            (
                c["case"],
                c["beforeVerdict"],
                c["decision"]["verdict"],
                c["decision"]["context"]["internet"],
            )
            for c in results
        ]
    )


if __name__ == "__main__":
    main()
