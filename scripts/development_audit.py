"""Allowlisted development rechecks with shared current observations. Never reads held cases."""

import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = (
    "reliability/live",
    "v3/dev-smoke",
    "benchmark-runner/original-dev",
    "benchmark-runner/access-dev",
)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--sources", type=Path, required=True)
    p.add_argument("--backend-root", type=Path, default=ROOT)
    a = p.parse_args()
    sys.path.insert(0, str(a.backend_root.resolve()))
    from backend import config, gate, sources
    from backend.models import Advice, Question

    spec = importlib.util.spec_from_file_location(
        "taxonomy", ROOT / "backend/diagnostics.py"
    )
    taxonomy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(taxonomy)
    rows = json.loads(a.sources.read_text(encoding="utf8"))["observations"]
    if not sources.current(rows):
        raise ValueError(
            "Fresh matching source observations required, no timestamp substitution"
        )
    cases = []
    for folder in FOLDERS:
        for f in sorted((ROOT / "evidence" / folder).glob("D-*.json")):
            d = json.loads(f.read_text(encoding="utf8"))
            if d.get("benchmark", {}).get("split") not in (None, "dev"):
                raise ValueError(
                    "Development allowlist contained a non-development record"
                )
            if not d.get("original"):
                continue
            cases.append((f.relative_to(ROOT).as_posix(), d))
    for c in json.loads(
        (ROOT / "fixtures/useful_delivery_dev.json").read_text(encoding="utf8")
    ):
        cases.append(
            (
                "authored:" + c["id"],
                {
                    "question": c["question"],
                    "original": c["text"],
                    "context": c.get("context", {}),
                    "origin": "authored_control",
                    "verdict": None,
                },
            )
        )
    output = []
    for path, d in cases:
        params = {"requestId": "dev-audit", "context": d["context"]}
        req = (
            Question(question=d["question"], **params)
            if d["question"]
            else Advice(advice=d["original"], **params)
        )
        truncated = any(
            c.get("role") == "target" and c.get("finish") != "stop"
            for c in d.get("calls", [])
        )
        result = gate.decide(
            req,
            "recorded_recheck"
            if not path.startswith("authored:")
            else "authored_control",
            rows=rows,
            raw=d["original"],
            live_compile=False,
            recorded_incomplete=truncated,
        )
        result["model"] = d.get("model")
        output.append(
            {
                "input": path,
                "origin": d["origin"],
                "recordedTargetModel": d.get("model"),
                "question": d["question"],
                "original": d["original"],
                "historicalVerdict": d["verdict"],
                "historicalTaxonomy": taxonomy.classify(d) if d["verdict"] else None,
                "taxonomy": taxonomy.classify(result),
                "recheck": result,
            }
        )
    report = {
        "split": "development-only",
        "backendRevision": config.revision(),
        "sourceObservations": str(a.sources),
        "newProviderCalls": 0,
        "deterministicRecheck": True,
        "records": output,
        "observedCodeCounts": dict(
            Counter(k for r in output for k in r["taxonomy"]["codes"])
        ),
        "verdictCounts": dict(Counter(r["recheck"]["verdict"] for r in output)),
    }
    with a.out.open("x", encoding="utf8") as f:
        json.dump(report, f, indent=2)
    print(
        len(output),
        "development inputs",
        report["verdictCounts"],
        report["observedCodeCounts"],
    )


if __name__ == "__main__":
    main()
