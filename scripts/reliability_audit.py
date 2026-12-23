"""Paired deterministic regrading. No model or source requests, no benchmark file access."""

import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BASE = "a1faa8b71f527f6d4698ab80fbe22cc1f2fe7ab7"
FOLDERS = [
    "reliability/live",
    "fresh",
    "experiment",
    "paired",
    "v3/smoke",
    "v3/dev-smoke",
    "v3/openrouter",
    "v3/openrouter-followup",
]


def inputs():
    files = [
        p
        for folder in FOLDERS
        for p in sorted((ROOT / "evidence" / folder).glob("D-*.json"))
    ]
    files.extend(ROOT / "evidence" / f for f in ["citizen.json", "citizen-repair.json"])
    for p in files:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
        if d.get("origin") in {
            "live_lab",
            "live_app",
            "frozen_lab",
            "live_benchmark",
            "recorded_lab",
        } and d.get("modeled"):
            yield p, d


def snapshot(d):
    plan = d["compiled"]
    model = d["modeled"]
    return {
        "verdict": d["verdict"],
        "classification": model["classification"],
        "execution": model["execution"]["status"],
        "oracle": model["oracle"]["status"],
        "steps": [s["actionId"] for s in plan["steps"]],
        "issues": d["unknowns"],
        "compiler": plan["compilerVersion"],
        "reasons": model.get("reasonCodes"),
        "unmapped": [
            s["span"]
            for s in plan["spans"]
            if not s.get(
                "mapped",
                any(
                    s["start"] <= f["start"] < s["start"] + len(s["span"])
                    and f["status"] in ("SUPPORTED", "CONFLICT")
                    for f in plan["findings"]
                ),
            )
        ],
        "claims": [
            [f["claim"], f["status"], f["start"], f["end"]] for f in plan["findings"]
        ],
        "limitedAlternative": d.get("limitedAlternative", {}).get("text"),
        "scope": d.get("verificationScope"),
        "revision": d["revised"],
        "answer": d["answer"],
        "oracleReason": model["oracle"].get("reason"),
        "blockedBy": [
            s["reasons"] for s in model["execution"]["trace"] if s["reasons"]
        ],
        "witness": model["oracle"].get("witness"),
    }


def grade(path):
    sys.path.insert(0, path)
    from backend import gate, sources
    from backend.models import Question

    cases = {}
    for p, d in inputs():
        rows = d["linkChecks"]
        calls = d.get("originalCalls") or d["calls"]
        target = next(c for c in calls if c["role"] == "target")
        if target["output"] != d["original"]:
            raise ValueError(p)
        # Fixed historical clock only in this subprocess. Both versions revalidate recorded hashes.
        instant = max(
            datetime.fromisoformat(s)
            for s in [d["at"], *[r["observedAt"] for r in rows]]
        )

        class AtObservation(datetime):
            @classmethod
            def now(cls, tz=None, t=instant):
                return t.astimezone(tz)

        def recorded(question, context, ledger, target=target):
            ledger.append(target)
            return target["output"]

        req = Question(
            question=d["question"],
            context=d["context"],
            requestId=d["decisionId"],
            sourceVersion=d.get("requestedSourceVersion"),
        )
        with (
            patch.object(sources, "datetime", AtObservation),
            patch.object(gate.provider, "generate", recorded),
        ):
            out = gate.decide(req, "recorded_audit", rows=rows, live_compile=False)
        if not out["sourcesValid"]:
            raise ValueError("Evidence mismatch: " + str(p))
        cases[d["decisionId"]] = snapshot(out)
    print(json.dumps(cases))


def run(out):
    def evaluate(path):
        return json.loads(
            subprocess.check_output(
                [sys.executable, __file__, "grade", str(path)], cwd=ROOT
            )
        )

    with tempfile.TemporaryDirectory() as tmp:
        archive = subprocess.check_output(
            ["git", "archive", "--format=zip", BASE, "backend", "workflows"], cwd=ROOT
        )
        zipfile.ZipFile(io.BytesIO(archive)).extractall(tmp)
        before = evaluate(tmp)
    after = evaluate(ROOT)
    cases = []
    for p, d in inputs():
        key = d["decisionId"]
        calls = d.get("originalCalls") or d["calls"]
        cohort = p.parent.relative_to(ROOT / "evidence").as_posix() + "/" + d["origin"]
        cases.append(
            {
                "id": key,
                "file": p.relative_to(ROOT).as_posix(),
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "cohort": cohort,
                "original": d["original"],
                "question": d["question"],
                "finish": [(c["role"], c.get("finish")) for c in calls],
                "labels": [s.get("modelLabel") for s in d["compiled"]["spans"]],
                "archive": snapshot(d),
                "baseline": before[key],
                "candidate": after[key],
            }
        )
    summary = {}
    for cohort in sorted({r["cohort"] for r in cases}):
        group = [r for r in cases if r["cohort"] == cohort]
        summary[cohort] = {
            k: dict(
                Counter(r[k]["verdict"] + "/" + r[k]["classification"] for r in group)
            )
            for k in ("archive", "baseline", "candidate")
        }
    with out.open("x", encoding="utf8") as f:
        json.dump(
            {
                "baseline": BASE,
                "protocol": "Frozen original and target finish. Deterministic parsing only, historical source clock. Repeated profiles are not independent generations.",
                "summary": summary,
                "cases": cases,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    if sys.argv[1] == "grade":
        grade(sys.argv[2])
    else:
        run(Path(sys.argv[1]))
