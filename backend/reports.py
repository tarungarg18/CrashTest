"""Versioned study publication and read-only compatibility with saved evidence."""

import json

from . import config

DESTINATIONS = {
    "held": "held-scored-v3.json",
    "development": "development-scored-v1.json",
    "comparison": "comparison-scored-v1.json",
    "candidate": "candidate-scored-v2.json",
    "model-quality": "model-quality-scored-v1.json",
}
PUBLIC = (
    "evidence/code-review-v1/development-pending.json",
    "evidence/useful-delivery-v1/development-pending.json",
    "evidence/scientific-readiness/held-scores.json",
    "evidence/code-review-v1/comparison-pending.json",
    "evidence/code-review-v1/model-quality-pending.json",
    "evaluation/v1/original-dev/pending.json",
    "evaluation/v1/access-dev/pending.json",
)


def study(report):
    names = {g.get("group", {}).get("dataset") for g in report.get("groups", [])}
    names.add(report.get("study"))
    for prefix, key in [
        ("comparison-dev", "comparison"),
        ("development-audit", "development"),
        ("useful-delivery-validation", "candidate"),
        ("model-quality-dev", "model-quality"),
    ]:
        if any(isinstance(n, str) and n.startswith(prefix) for n in names):
            return key
    groups = report.get("groups", [])
    if groups and all(g.get("group", {}).get("split") == "held" for g in groups):
        return "held"
    return "legacy-pilot"


def available(root, directory=None):
    directory = directory or root / "data"
    paths = [(directory / name, "data/" + name) for name in DESTINATIONS.values()]
    paths += [
        (directory / name, "data/" + name)
        for name in ("scored-v1.json", "pending-v1.json")
    ]
    paths += [(root / name, name) for name in PUBLIC]
    result, seen = [], set()
    for path, name in paths:
        if not path.is_file():
            continue
        report = json.loads(path.read_text(encoding="utf8"))
        if not isinstance(report, dict) or not isinstance(report.get("groups"), list):
            raise TypeError("Invalid saved evaluation report: " + name)
        kind = study(report)
        identity = (kind, report.get("batch") or config.digest(report))
        if identity in seen:
            continue
        seen.add(identity)
        result.append(
            {
                "file": name,
                "study": kind,
                "report": report,
                "storage": "local"
                if path.parent == directory
                else "committed-evidence",
            }
        )
    return result
