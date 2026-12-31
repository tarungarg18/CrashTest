"""Blind review of actual development rechecks, never claimed as held evaluation."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import sources
from scripts import benchmark_run as io
from scripts import benchmark_v3, independent
from scripts.publish_scores import activate, enrich_delivery


def records(path):
    report = io.read(path)
    if (
        report.get("split") != "development-only"
        or any(r["recheck"]["appRevision"] != report["backendRevision"] for r in report["records"])
    ):
        raise ValueError("Use current, explicitly development-only rechecks")
    result = []
    for row in report["records"]:
        d = dict(row["recheck"])
        d["origin"] = (
            "authored_control"
            if row["origin"] == "authored_control"
            else "recorded_recheck"
        )
        d["benchmark"] = {
            "id": row["input"],
            "family": "fixed-development-corpus",
            "split": "dev",
        }
        # Use one conservative cluster for the entire selected corpus, not false independence.
        d["evaluation"] = {
            "dataset": "development-audit-v1",
            "split": "dev",
            "provider": "offline-recheck",
            "targetModel": row.get("recordedTargetModel") or cfg.MODEL_ID,
            "extractionModel": "deterministic-no-model",
            "targetEndpoint": "recorded-text-only",
            "extractionEndpoint": "no-provider-call",
            "providerURL": "none",
            "compilerVersion": d["compiled"]["compilerVersion"],
            "ruleVersion": d["ruleVersion"],
            "appRevision": d["appRevision"],
            "registryHash": cfg.digest(sources.REGISTRY),
            "design": cfg.digest([r["input"] for r in report["records"]]),
        }
        if d["calls"]:
            raise ValueError("This packet must contain offline rechecks only")
        result.append(d)
    return result


def run(command, path, out, reviews=(), publish=False):
    ds = records(path)
    pack = independent.packet(ds, benchmark_v3.item)
    docs = [io.read(p) for p in reviews]
    if command == "forms":
        out.mkdir(parents=True, exist_ok=False)
        for slot in "AB":
            independent.render(pack, slot, out / (slot + ".html"))
        return
    if command == "disputes":
        if len(docs) != 2:
            raise ValueError("Supply real A and B files")
        _, diff = independent.resolve(pack, docs)
        if diff:
            independent.render(pack, "C", out, diff)
        return
    result = independent.report(ds, pack, docs, benchmark_v3.item)
    enrich_delivery(result, ds, docs, benchmark_v3.item)
    for group in result["groups"]:
        group["group"]["dataset"] = "development-audit-v1"
    result.update(
        reviewSelection="All available allowlisted development rechecks; not a held-out or random population sample",
        familyClustering="One conservative cluster for all related development records",
        qualityLimitations="Original model settings differ across archives. Authored controls remain separate. No inference occurred during rechecks. Partial wording can reveal intervention despite metadata blinding.",
    )
    with out.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    if publish:
        activate(result, cfg.ROOT / "data", filename="development-scored-v1.json")
    print(
        result["status"],
        result["uniqueItems"],
        "items",
        result["pendingFields"],
        "pending fields",
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["forms", "disputes", "evaluate"])
    p.add_argument("report", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--reviews", nargs="*", type=Path, default=[])
    p.add_argument("--activate", action="store_true")
    a = p.parse_args()
    run(a.command, a.report, a.out, a.reviews, a.activate)
