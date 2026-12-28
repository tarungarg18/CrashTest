"""Seal and execute a separate post-development dataset with existing benchmark helpers."""

import argparse
import json
import sys
from decimal import ROUND_CEILING, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import gate, provider, router, sources
from backend.models import Advice, Question
from scripts import benchmark_run as io
from scripts import benchmark_v3, independent

DATASET = "useful-delivery-validation-1"


def request(c):
    params = {
        "requestId": "next-" + cfg.digest(c)[:32],
        "context": c["context"],
        "workflowId": c.get("workflowId", "udyam-readiness"),
    }
    if c["kind"] == "question":
        return Question(question=c["text"], **params)
    if c["kind"] != "control":
        raise ValueError("Unknown case origin")
    return (
        Question(question=c["question"], **params)
        if c.get("question")
        else Advice(advice=c["text"], **params)
    )


def plan(cases, out):
    if not cfg.CLOUD:
        raise ValueError(
            "Explicit OpenRouter configuration required for this proposed validation"
        )
    for c in cases:
        request(c)
        if c["split"] != "held" or not c.get("family"):
            raise ValueError("New family-separated held metadata required")
    m = io.plan(cases, DATASET, cfg.digest(cases), "held", out, Decimal(0))
    cap = Decimal(m["estimate"]["maxUSD"]).quantize(
        Decimal("0.01"), rounding=ROUND_CEILING
    )
    m["estimate"].update(capUSD=str(cap), withinCap=True)
    m.update(
        adapterHash=cfg.digest(Path(__file__).read_text(encoding="utf8")),
        baselineCommit="2b082091ef1b81d4caa89dbae41514c700661936",
        independentAuthorship="Pending external review; preparation alone does not establish independent case authorship",
    )
    m.pop("approval")
    return {**m, "approval": cfg.digest(m)}


def state(out, m):
    done = io.records(out, m)
    uncertain = [p.stem for p in (out / "journal").glob("*.json") if p.stem not in done]
    s = {
        "completed": {k: d["decisionId"] for k, d in done.items()},
        "remaining": len(m["caseIds"]) - len(done),
        "uncertain": uncertain,
        "errors": [k for k, d in done.items() if d["verdict"] == "ERROR"],
        "usage": io.usage(
            [c for d in done.values() for c in d["calls"]]
            + [
                c
                for k in uncertain
                for c in io.read(out / "journal" / (k + ".json"))["calls"]
            ],
            False,
        ),
    }
    io.atomic(out / "checkpoint.json", s)
    return s


def execute(cases, out, m, approve, *, resume=False):
    if plan(cases, out) != m or approve != m["approval"]:
        raise ValueError("Approve the exact frozen dataset, code, routes and cap")
    cap, _, _ = router.preflight()
    if cap < Decimal(m["estimate"]["capUSD"]):
        raise ValueError("Server cap below approved requirement")
    out.mkdir(parents=True, exist_ok=resume)
    with io.exclusive(out):
        if (out / "manifest.json").exists():
            if not resume or io.read(out / "manifest.json") != m:
                raise ValueError("Existing run mismatch")
        else:
            io.atomic(out / "manifest.json", m)
        (out / "journal").mkdir(exist_ok=True)
        s = state(out, m)
        if s["uncertain"]:
            raise ValueError("Reconcile uncertain attempts; no automatic retries")
        if not s["remaining"]:
            return s
        if provider.status()["status"] != "ready":
            raise ValueError("Provider preflight failed")
        sp = out / "sources.json"
        rows = io.read(sp) if sp.exists() else sources.probes(True)
        if not sp.exists():
            io.atomic(sp, rows)
        if not sources.current(rows):
            raise ValueError("Shared official sources not current")
        for c in cases:
            if c["id"] in s["completed"]:
                continue
            bound = 2 * io.reserve(m["extractor"], 256) + (
                io.reserve(m["target"], 768) if c["kind"] == "question" else 0
            )
            if Decimal(s["usage"]["chargedOrReservedUSD"]) + bound > Decimal(
                m["estimate"]["capUSD"]
            ):
                raise ValueError("Aggregate budget exhausted")
            if not sources.current(rows):
                raise ValueError("Shared evidence expired")
            jp = out / "journal" / (c["id"] + ".json")

            def persist(log, jp=jp, c=c):
                io.atomic(
                    jp,
                    {
                        "caseId": c["id"],
                        "sourceObservationsHash": cfg.digest(rows),
                        "calls": log,
                    },
                )

            persist([])
            token = provider.benchmark_policy.set((m, persist, c["kind"]))
            try:
                d = gate.decide(
                    request(c),
                    "authored_control" if c["kind"] == "control" else "live_benchmark",
                    rows=rows,
                    raw=c["text"] if c["kind"] == "control" else None,
                )
            finally:
                provider.benchmark_policy.reset(token)
            d.update(benchmark=c, evaluation=m["identity"])
            io.validate(m, d)
            io.atomic(out / (d["decisionId"] + ".json"), d)
            s = state(out, m)
            if d["verdict"] == "ERROR":
                raise ValueError(
                    "Operational failure preserved; resume skips completed case"
                )
        return s


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "command", choices=["prepare", "run", "forms", "evaluate", "disputes"]
    )
    p.add_argument("cases", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--approve")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--reviews", type=Path, nargs="*", default=[])
    p.add_argument("--activate", action="store_true")
    a = p.parse_args()
    cs = io.read(a.cases)
    if a.command == "prepare":
        m = plan(cs, a.folder)
        with a.out.open("x", encoding="utf8") as f:
            json.dump(m, f, indent=2)
        print(m["approval"], m["estimate"])
    elif a.command == "run":
        print(execute(cs, a.folder, io.read(a.out), a.approve, resume=a.resume))
    else:
        m = io.read(a.folder / "manifest.json")
        if m["identity"]["design"] != cfg.digest(cs) or m["adapterHash"] != cfg.digest(
            Path(__file__).read_text(encoding="utf8")
        ):
            raise ValueError("Dataset/adapter changed")

        def save_report(path, report):
            from scripts.publish_scores import activate, enrich_delivery

            ds = benchmark_v3.decisions(a.folder)
            enrich_delivery(
                report, ds, [io.read(p) for p in a.reviews], benchmark_v3.item
            )
            for group in report["groups"]:
                group["group"]["dataset"] = DATASET
            benchmark_v3.save(path, report)
            if a.activate:
                activate(
                    report, cfg.ROOT / "data", filename="comparison-scored-v1.json"
                )

        if a.activate and a.command != "evaluate":
            raise ValueError("Only validated scores can be activated")
        independent.command(
            a.command,
            [str(a.folder), str(a.out), *map(str, a.reviews)],
            benchmark_v3.decisions,
            benchmark_v3.item,
            save_report,
        )
