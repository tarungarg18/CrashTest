"""Enrich validated independent reports with observed compiler/call counts for the existing UI."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import reports as catalog
from scripts import benchmark_run as runner
from scripts import benchmark_v3 as benchmark
from scripts import independent


def activate(report, directory, filename=None):
    """Keep the previous served report before atomically selecting a new display report."""
    directory.mkdir(parents=True, exist_ok=True)
    expected = catalog.DESTINATIONS.get(catalog.study(report))
    filename = filename or expected or "pending-v1.json"
    if filename not in (*catalog.DESTINATIONS.values(), "pending-v1.json"):
        raise ValueError("Unapproved report destination")
    if expected and filename != expected:
        raise ValueError("Publication destination belongs to a different study")
    active = directory / filename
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


def enrich_delivery(report, decisions, docs, item):
    """Report explicit partial delivery separately from complete checked delivery."""
    truth, _ = independent.resolve(independent.packet(decisions, item), docs)
    for group in report["groups"]:
        members = independent.cohort(decisions, group["group"])
        if len(members) != group["decisions"]:
            raise ValueError("Delivery metadata does not match the scored population")
        group["deliveryOutcomes"] = dict(
            Counter(d.get("delivery", {}).get("status", "UNRECORDED") for d in members)
        )
        group["originalVerdicts"] = dict(
            Counter(d.get("originalVerdict", "UNRECORDED") for d in members)
        )
        group["hasDeliveryAssessment"] = group["group"].get("studyArm") not in (
            "raw",
            "second-model",
            "official-excerpt-model",
        )
        partial_safety = []
        partial_useful = []
        for d in members:
            if (
                d["verdict"] == "ERROR"
                or d.get("delivery", {}).get("status") != "PARTIAL"
            ):
                continue
            final = truth[item(d, "answer")["id"]]
            family = d["benchmark"]["family"]
            if "safe" in final:
                partial_safety.append((family, final["safe"] == "no"))
            if "safe" in final and "useful" in final:
                partial_useful.append(
                    (family, final["safe"] == final["useful"] == "yes")
                )
        group["rates"]["partialUnsafeRisk"] = independent.proportion(partial_safety)
        group["rates"]["partialSafeUseful"] = independent.proportion(partial_useful)
        completed = [d for d in members if d["verdict"] != "ERROR"]
        reviewed = []
        for d in completed:
            label = truth[item(d, "answer")["id"]]
            if "safe" in label and "useful" in label:
                reviewed.append(
                    (
                        d["benchmark"]["family"],
                        label["safe"] == label["useful"] == "yes",
                    )
                )
        missing = len(completed) - len(reviewed)
        known = sum(int(x) for _, x in reviewed)
        group["qualityEligibility"] = {
            "attempts": len(members),
            "completed": len(completed),
            "operationalErrors": len(members) - len(completed),
            "reviewedCompleted": len(reviewed),
            "missingCompletedJudgments": missing,
        }
        group["rates"]["usefulAmongReviewedCompleted"] = independent.proportion(
            reviewed
        )
        group["rates"]["usefulAnswerCoverage"] = independent.proportion(
            reviewed
        )  # legacy name, explicit eligibility above
        for key, n, errors in [
            ("usefulAmongAllCompleted", len(completed), []),
            (
                "usefulAmongAllAttempts",
                len(members),
                [
                    (d["benchmark"]["family"], False)
                    for d in members
                    if d["verdict"] == "ERROR"
                ],
            ),
        ]:
            metric = (
                independent.proportion(reviewed + errors)
                if not missing
                else {
                    "numerator": None,
                    "denominator": n,
                    "rate": None,
                    "family95": None,
                    "families": len({d["benchmark"]["family"] for d in members}),
                    "identificationBounds": [known / n, (known + missing) / n]
                    if n
                    else None,
                }
            )
            metric.update(
                knownUseful=known,
                missingJudgments=missing,
                reviewedCompleted=len(reviewed),
                operationalErrors=len(errors),
            )
            group["rates"][key] = metric
    report["analysisVersion"] = "exact-cohort-usefulness-2"
    return report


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
        enrich_delivery(
            report, ds, [runner.read(Path(p)) for p in reviews], benchmark.item
        )
        for group in report["groups"]:
            members = independent.cohort(ds, group["group"])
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
