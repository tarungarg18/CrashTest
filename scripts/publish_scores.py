"""Enrich validated independent reports with observed compiler/call counts for the existing UI."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from scripts import benchmark_run as runner
from scripts import benchmark_v3 as benchmark
from scripts import independent


def activate(report, directory):
    """Keep the previous served report before atomically selecting a new display report."""
    directory.mkdir(parents=True, exist_ok=True)
    active = directory / "pending-v1.json"
    with runner.exclusive(directory):
        if active.exists():
            old = runner.read(active)
            history = directory / "report-history"
            history.mkdir(exist_ok=True)
            saved = history / (cfg.digest(old) + ".json")
            if saved.exists():
                if runner.read(saved) != old:
                    raise ValueError("Archived report changed")
            else:
                with saved.open("x", encoding="utf8") as f:
                    json.dump(old, f, indent=2)
        runner.atomic(active, report)
    return active


def latency(calls):
    times = sorted(
        c["elapsedMs"]
        for c in calls
        if isinstance(c.get("elapsedMs"), int) and c["elapsedMs"] >= 0
    )
    return {
        "n": len(times),
        "p50": times[math.ceil(len(times) * 0.5) - 1] if times else None,
        "p95": times[math.ceil(len(times) * 0.95) - 1] if times else None,
    }


def publish(folders, out, reviews=()):
    if len(folders) > 1 and reviews:
        raise ValueError(
            "Review files belong to one packet. Publish one reviewed run at a time."
        )
    reports = []
    for folder in folders:
        captured = []
        independent.command(
            "evaluate",
            [str(folder), str(out), *map(str, reviews)],
            benchmark.decisions,
            benchmark.item,
            lambda path, data, captured=captured: captured.append(data),
        )
        report = captured[0]
        ds = benchmark.decisions(folder)
        for group in report["groups"]:
            meta = group["group"]
            members = [
                d
                for d in ds
                if d["origin"] == meta["origin"]
                and d["context"]["language"] == meta["language"]
                and ("access-v1" if d["benchmark"].get("pairId") else "v3")
                == meta["dataset"]
                and d["benchmark"]["split"] == meta["split"]
            ]
            counts = Counter(f["status"] for d in members for f in d["findings"])
            group["compiledClaims"] = {
                "supported": counts["SUPPORTED"],
                "conflict": counts["CONFLICT"],
                "unresolved": counts["UNRESOLVED"] + counts["UNAPPROVED"],
                "unmappedSpans": sum(
                    not s["mapped"]
                    for d in members
                    for s in d.get("compiled", {}).get("spans", [])
                ),
                "decisionDenominator": len(members),
                "withCompiledPlan": sum(bool(d.get("compiled")) for d in members),
                "scope": "Original answer compiler classifications, pending independent human validation",
            }
            group["targetLatencyMs"] = latency(
                [c for d in members for c in d["calls"] if c["role"] == "target"]
            )
            group["compilerLatencyMs"] = latency(
                [c for d in members for c in d["calls"] if c["role"] == "compiler"]
            )
        reports.append(report)
    bundle = {
        "protocol": "independent-1-display-bundle",
        "status": "PENDING"
        if any(r["status"] == "PENDING" for r in reports)
        else "RESOLVED",
        "batch": cfg.digest([r["batch"] for r in reports]),
        "replacesBatches": [r["batch"] for r in reports],
        "sourceRuns": [str(p) for p in folders],
        "uniqueItems": sum(r["uniqueItems"] for r in reports),
        "pendingFields": sum(r["pendingFields"] for r in reports),
        "reviewFiles": sum(r["reviewFiles"] for r in reports),
        "groups": [g for r in reports for g in r["groups"]],
    }
    with out.open("x", encoding="utf8") as f:
        json.dump(bundle, f, indent=2)
    return bundle


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("folders", type=Path, nargs="+")
    p.add_argument("--reviews", type=Path, nargs="*", default=[])
    p.add_argument(
        "--activate",
        action="store_true",
        help="Archive and select this report for the local benchmark view",
    )
    a = p.parse_args()
    result = publish(a.folders, a.out, a.reviews)
    if a.activate:
        activate(result, cfg.ROOT / "data")
    print(
        result["status"],
        result["uniqueItems"],
        "items",
        result["pendingFields"],
        "pending fields",
    )
