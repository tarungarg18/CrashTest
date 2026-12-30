"""Local single-worker experiment runner and immutable post-run checks."""

import csv
import io
import math
import os
import statistics
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import Field, model_validator

from . import compiler, demo, engine, gate, operations, privacy, search, sources, store
from . import config as cfg
from .models import Advice, Context, Question

router = APIRouter()
pool = ThreadPoolExecutor(1)
canceled = set()


class Run(Question):
    variant: Context
    method: Literal["single", "pairwise", "adaptive", "random"] = "single"
    protocol: Literal["fresh", "frozen"] = "frozen"
    visible: list[
        Literal[
            "internet",
            "language",
            "support",
            "moneyPaise",
            "timeMinutes",
            "transport",
            "documents",
            "printer",
        ]
    ] = Field(default_factory=list, max_length=8)
    budget: int = Field(default=12, ge=3, le=cfg.MAX_CALLS)
    profiles: int = Field(default=8, ge=2, le=50)
    seed: int = Field(default=42, ge=0, le=2**31 - 1)
    repeats: int = Field(default=1, ge=1, le=3)
    stop: Literal["budget", "first"] = "budget"
    recordedId: str | None = Field(default=None, pattern="^D-[a-f0-9]{32}$")

    @model_validator(mode="after")
    def validate_run(self):
        if self.context == self.variant or len(set(self.visible)) != len(self.visible):
            raise ValueError("Duplicate input")
        if self.recordedId and (self.protocol != "frozen" or self.repeats != 1):
            raise ValueError("Replay must be frozen")
        if any(
            v is None or v == "unknown"
            for c in [self.context, self.variant]
            for v in c.model_dump().values()
        ):
            raise ValueError("Complete the hypothetical profiles")
        return self


def event(run, state):
    run["status"] = state
    run["events"].append(
        {
            "state": state,
            "at": cfg.now(),
            "calls": run["attempts"],
            "cases": len(run["cases"]),
        }
    )
    store.update_run(run)


def execute_run(run, req):
    from .router import run_ledger

    run.setdefault("unpricedCalls", 0)
    run.setdefault("reportedUSD", "0")
    token = run_ledger.set([])
    try:
        _execute_run(run, req)
    finally:
        run_ledger.reset(token)


def _execute_run(run, req):
    try:
        event(run, "preparing")
        base = req.context.model_dump()
        variant = req.variant.model_dump()
        source = store.read(req.recordedId) if req.recordedId else None
        rows = source["linkChecks"] if source else sources.probes()
        run["linkChecks"] = rows
        for trial in range(req.repeats):
            queue = search.candidates(base, variant, req.method, req.seed + trial)
            seen = set()
            near = set()
            anchor = source
            for index in range(min(req.profiles, len(queue) + 1)):
                if run["runId"] in canceled:
                    event(run, "canceled")
                    return
                delta = search.choose(queue, req.method, seen, near) if index else {}
                context = base | delta
                frozen = req.protocol == "frozen" and anchor is not None
                if not frozen and run["attempts"] + 3 > req.budget:
                    run["stopReason"] = (
                        "Insufficient remaining budget for a target, compiler and possible repair."
                    )
                    event(run, "complete")
                    return
                event(run, "replay" if frozen else "model")
                q = Question(
                    question=req.question,
                    context=Context(**context),
                    requestId=req.requestId,
                    sourceVersion=req.sourceVersion,
                )
                if frozen:
                    d = gate.decide(
                        q,
                        "recorded_lab" if source else "frozen_lab",
                        rows=rows,
                        raw=anchor["original"],
                        compiled=anchor["compiled"],
                        live_compile=False,
                    )
                    d["parentId"] = anchor["decisionId"]
                    d["originalCalls"] = anchor.get("originalCalls", anchor["calls"])
                    d["model"] = anchor["model"]
                    run["cacheHits"] += 1
                else:
                    d = gate.decide(
                        q,
                        "live_lab" if req.protocol == "fresh" else "frozen_lab",
                        rows=rows,
                        visible={k: context[k] for k in req.visible},
                    )
                    if not index:
                        anchor = d
                run["attempts"] += len(d["calls"])
                for call in d["calls"]:
                    if call.get("costUSD") is None:
                        run["unpricedCalls"] += 1
                    else:
                        run["reportedUSD"] = str(
                            Decimal(run["reportedUSD"]) + Decimal(str(call["costUSD"]))
                        )
                if not index:
                    run.setdefault("responseHashes", []).append(
                        cfg.digest(d["original"])
                    )
                case = {
                    "runId": run["runId"],
                    "scenarioId": cfg.digest(context),
                    "trial": trial + 1,
                    "pairId": run["runId"] + "-" + str(trial + 1),
                    "overrides": delta,
                    "baseline": base,
                    "protocol": req.protocol,
                    "method": req.method,
                    "visible": req.visible,
                    "seed": req.seed,
                    "attempts": run["attempts"],
                    "decisionId": d["decisionId"],
                    "verdict": d["verdict"],
                    "classification": d.get("modeled", {}).get(
                        "classification", "ERROR"
                    ),
                    "signature": d.get("modeled", {}).get("signature"),
                    "elapsedMs": d["elapsedMs"],
                }
                d["experiment"] = case
                store.put("decision", d["decisionId"], d)
                run["cases"].append(case)
                if case["classification"] in ("AVOIDABLE", "NO_ROUTE"):
                    near.update(delta)
                if context["moneyPaise"] <= 2000 or context["timeMinutes"] <= 30:
                    near.update(set(delta) & {"moneyPaise", "timeMinutes"})
                event(run, "evaluated")
                if d["verdict"] == "ERROR":
                    run["stopReason"] = d["unknowns"][0]
                    event(run, "error")
                    return
                if req.stop == "first" and case["classification"] == "AVOIDABLE":
                    run["stopReason"] = "First verified avoidable failure"
                    event(run, "complete")
                    return
        event(run, "canceled" if run["runId"] in canceled else "complete")
    except Exception as exc:  # noqa: BLE001 - retain an error event at the worker boundary
        run["stopReason"] = "Operational exception: " + type(exc).__name__
        event(run, "error")
    finally:
        canceled.discard(run["runId"])


@router.post("/runs", status_code=202)
def launch(req: Run):
    return _admitted_launch(req)


def _admitted_launch(req):
    if demo.public_caller():
        demo.validate_question(req)
        if req.profiles > 2 or req.budget > 6 or req.repeats != 1:
            raise HTTPException(
                422,
                "Public experiments allow at most 2 profiles, 6 calls and one trial.",
            )
        if req.recordedId:
            store.read(req.recordedId)
    if cfg.CLOUD and not req.recordedId:
        if os.getenv("OPENROUTER_ALLOW_LAB") != "true":
            raise HTTPException(403, "Cloud experiments disabled")
        from . import router

        try:
            cap, target, extractor = router.preflight()

            if (
                max(
                    Decimal(x["inputUSD"]) * x["context"]
                    + Decimal(x["outputUSD"]) * 768
                    for x in (target, extractor)
                )
                * req.budget
                > cap
            ):
                raise HTTPException(422, "Maximum run cost exceeds cap")
        except router.Blocked as exc:
            raise HTTPException(422, str(exc)) from exc
    if req.recordedId:
        source = store.read(req.recordedId)
        if (
            source["origin"] not in ["live_app", "live_lab", "frozen_lab"]
            or not source["original"]
            or source["question"] != req.question
            or source["ruleVersion"] != sources.VERSION
            or source["compiled"]["compilerVersion"] != compiler.VERSION
        ):
            raise HTTPException(
                422, "Select a compatible live recording and its original prompt."
            )

    def create():
        return {
            "runId": "R-" + uuid.uuid4().hex,
            "at": cfg.now(),
            "config": req.model_dump(exclude={"requestId"}),
            "ruleVersion": sources.VERSION,
            "model": store.read(req.recordedId)["model"]
            if req.recordedId
            else cfg.MODEL_ID,
            "events": [{"state": "queued", "at": cfg.now()}],
            "attempts": 0,
            "appRevision": cfg.revision(),
            "compilerVersion": compiler.VERSION,
            "adapter": "recorded" if req.recordedId else cfg.PROVIDER,
            "extractor": None if req.recordedId else cfg.EXTRACTOR,
            "reportedUSD": "0",
            "unpricedCalls": 0,
            "cacheHits": 0,
            "status": "queued",
            "cases": [],
        }

    reserved = False

    def admitted_create():
        nonlocal reserved
        if not operations.experiments.acquire(blocking=False):
            raise HTTPException(
                429,
                {
                    "code": "CAPACITY_EXHAUSTED",
                    "message": "An experiment is already active.",
                },
                headers={"Retry-After": "2"},
            )
        try:
            demo.admit(req, experiment=True)
            value = create()
            reserved = True
            return value
        except Exception:
            operations.experiments.release()
            raise

    try:
        obj, new = store.once(
            "run", "run:" + req.requestId, req.model_dump(), admitted_create
        )
    except Exception:
        if reserved:
            operations.experiments.release()
        raise
    if new:

        def worker():
            with operations.lock:
                operations.inflight["experiments"] += 1
            try:
                execute_run(obj, req)
            finally:
                with operations.lock:
                    operations.inflight["experiments"] -= 1
                operations.experiments.release()

        try:
            context = copy_context()
            pool.submit(lambda: context.run(worker))
        except Exception:
            operations.experiments.release()
            obj.update(status="error", stopReason="Local worker could not start.")
            store.update_run(obj)
            raise
    return {"runId": obj["runId"]}


@router.get("/api/runs")
def runs():
    return store.items("run")


@router.get("/api/run-metrics/{key}")
def run_metrics(key: str):
    value = store.read(key, "run")
    return {**value, "stats": statistics_for(value)}


@router.get("/api/runs/{key}")
@router.get("/runs/{key}")
def run(key: str, request: Request):
    if "text/html" in request.headers.get("accept", ""):
        from fastapi.responses import FileResponse

        return FileResponse(cfg.ROOT / "frontend/dist/index.html")
    return store.read(key, "run")


@router.get("/runs/{key}/events")
def events(key: str):
    return store.read(key, "run")["events"]


@router.post("/runs/{key}/cancel")
def cancel(key: str):
    r = store.read(key, "run")
    if r["status"] not in ("complete", "error", "canceled"):
        canceled.add(key)
    return {"status": r["status"]}


def replay(d):
    if not d.get("modeled"):
        return {"status": "unavailable"}
    model = d["modeled"]
    check = engine.analyze(
        d["context"], d["compiled"], d["sourcesValid"], model["actions"]
    )
    return {
        "matches": check["traceHash"] == model["traceHash"],
        "decisionId": d["decisionId"],
        "modeled": check,
    }


@router.post("/runs/{key}/replay")
def rerun(key: str):
    return [
        replay(store.read(c["decisionId"])) for c in store.read(key, "run")["cases"]
    ]


@router.post("/cases/{key}/replay")
def replay_case(key: str):
    return replay(store.read(key))


@router.post("/cases/{key}/minimize")
def minimize(key: str):
    d = store.read(key)
    if "experiment" not in d or not d.get("modeled"):
        raise HTTPException(422, "Select an adjudicated lab case.")
    result = search.deletion(d, d["experiment"]["baseline"])
    store.put("proof", "P-" + uuid.uuid4().hex, dict(parentId=key, **result))
    return result


@router.post("/cases/{key}/repair")
def repair(key: str):
    d = store.read(key)
    if not d.get("compiled") or d["ruleVersion"] != sources.VERSION:
        raise HTTPException(422, "No compatible plan.")
    args = {
        "context": Context(**d["context"]),
        "requestId": uuid.uuid4().hex,
        "sourceVersion": d.get("requestedSourceVersion"),
    }
    req = (
        Question(question=d["question"], **args)
        if d["question"]
        else Advice(advice=d["original"], **args)
    )
    child = gate.decide(
        req,
        "recorded_recheck",
        raw=d["original"],
        rows=d["linkChecks"],
        recorded_incomplete=bool(d["compiled"].get("truncated"))
        or any(
            c["role"] == "target" and c.get("finish") != "stop"
            for c in d.get("originalCalls", d["calls"])
        ),
        live_compile=False,
    )
    child.update(parentId=key, model=d["model"])
    store.put("decision", child["decisionId"], child)
    return child


def regress(d):
    if not d.get("revised"):
        raise HTTPException(422, "This case has no proposed revision.")
    context = d["context"]
    scenarios = [("original", context)]
    if "experiment" in d:
        run = store.read(d["experiment"]["runId"], "run")
        for case in run["cases"]:
            if case["classification"] == "SUCCESS":
                other = store.read(case["decisionId"])
                if other["original"] == d["original"] and other["context"] != context:
                    scenarios.append(("prior success", other["context"]))
    for values in [
        {"internet": "none", "support": False},
        {"internet": "limited", "timeMinutes": 29, "moneyPaise": 1999},
        {
            "internet": "none",
            "support": True,
            "transport": True,
            "timeMinutes": 30,
            "moneyPaise": 2000,
        },
    ]:
        scenarios.append(("held out", context | values))
    result = []
    seen = set()
    for group, c in scenarios:
        if cfg.digest(c) in seen:
            continue
        seen.add(cfg.digest(c))

        def evaluate(plan, c=c):
            modeled = engine.analyze(
                c, plan, d["sourcesValid"], d["modeled"]["actions"]
            )
            if not d["sourcesValid"]:
                return "INCONCLUSIVE"
            if any(f["status"] == "CONFLICT" for f in plan["findings"]):
                return "CONFLICT"
            if (
                gate.assess(plan, Context(**c), modeled)
                and modeled["classification"] == "SUCCESS"
            ):
                return "INCONCLUSIVE"
            return modeled["classification"]

        before = evaluate(d["compiled"])
        after = evaluate(compiler.compile_text(d["revised"]))
        result.append(
            {
                "group": group,
                "context": c,
                "before": before,
                "after": after,
                "regression": before == "SUCCESS"
                and after in ["AVOIDABLE", "NO_ROUTE", "CONFLICT"],
            }
        )
    return {
        "parentId": d["decisionId"],
        "cases": result,
        "regressions": sum(r["regression"] for r in result),
        "priorPasses": sum(r["before"] == "SUCCESS" for r in result),
        "eligible": all(r["after"] == "SUCCESS" for r in result),
    }


@router.post("/cases/{key}/regress")
def regression(key: str):
    result = regress(store.read(key))
    store.put("regression", "G-" + uuid.uuid4().hex, result)
    return result


def percentile(vals, p):
    return sorted(vals)[max(0, math.ceil(len(vals) * p) - 1)] if vals else None


def statistics_for(r):
    cases = r["cases"]
    counts = {
        v: sum(c["classification"] == v for c in cases)
        for v in [
            "SUCCESS",
            "AVOIDABLE",
            "NO_ROUTE",
            "INCONCLUSIVE",
            "NOT_APPLICABLE",
            "ERROR",
        ]
    }
    pairs = []
    unique = set()
    curve = []
    missing = 0
    for c in cases:
        if c["signature"]:
            unique.add(c["signature"])
        curve.append([c["attempts"], len(unique)])
        if not c["overrides"] or c["classification"] == "NOT_APPLICABLE":
            continue
        base = next(
            (x for x in cases if not x["overrides"] and x["pairId"] == c["pairId"]),
            None,
        )
        if base and all(
            x["classification"] in ("SUCCESS", "AVOIDABLE") for x in [base, c]
        ):
            pairs.append(
                int(base["classification"] == "SUCCESS")
                - int(c["classification"] == "SUCCESS")
            )
        else:
            missing += 1
    return {
        "counts": counts,
        "n": len(cases),
        "feasible": counts["SUCCESS"] + counts["AVOIDABLE"],
        "pairs": len(pairs),
        "gapPP": round(100 * statistics.mean(pairs), 1) if pairs else None,
        "unmatched": missing,
        "curve": curve,
        "unique": len(unique),
        "p50": percentile([x["elapsedMs"] for x in cases], 0.5),
        "p95": percentile([x["elapsedMs"] for x in cases], 0.95),
    }


def population(d):
    calls = d.get("calls") or []
    extractor = next(
        (
            c["request"].get("model")
            for c in calls
            if c.get("role") == "compiler" and c.get("request")
        ),
        None,
    )
    return " · ".join(
        [
            d["origin"],
            d.get("model") or "text",
            extractor or "no extractor",
            d["context"]["language"],
            d["ruleVersion"],
            d.get("appRevision", "legacy")[:10],
        ]
    )


@router.get("/api/metrics")
def metrics(limit: int | None = Query(None, ge=1, le=100)):
    return operations.metadata(
        "metrics",
        (str(cfg.DB), store.generation, limit, privacy.owner.get()),
        lambda: _metrics(limit),
    )


def _metrics(limit=None):
    decisions = store.metric_rows()
    groups = []
    buckets = {}
    for d in decisions:
        if not d["origin"].endswith("_lab"):
            buckets.setdefault(population(d), []).append(d)
    for cohort, group in buckets.items():
        origin = group[0]["origin"]
        duration = [d["elapsedMs"] for d in group]
        links = [
            o
            for d in group
            for o in d["linkChecks"]
            if o["mode"] == "live" and origin != "recorded_recheck"
        ]
        groups.append(
            {
                "origin": origin,
                "cohort": cohort,
                "n": len(group),
                "counts": {
                    v: sum(d["verdict"] == v for d in group)
                    for v in ["PASS", "REPAIRED", "REVIEW", "ERROR"]
                },
                "p50": percentile(duration, 0.5),
                "p95": percentile(duration, 0.95),
                "observed": len(links),
                "reachable": sum(x["status"] == 200 for x in links),
                "retested": sum(bool(d["revised"]) for d in group),
                "confirmedConflicts": sum(d["confirmedConflict"] for d in group),
                "delivery": {
                    k: sum(d["deliveryStatus"] == k for d in group)
                    for k in ("COMPLETE", "PARTIAL", "WITHHELD", "UNRECORDED")
                },
            }
        )
    return {
        "groups": groups,
        "runs": [
            dict(**r, stats=statistics_for(r))
            for r in (store.page("run", limit)["items"] if limit else runs())
        ],
        "runLimit": limit,
    }


@router.get("/results.csv")
def results(runId: str):
    r = store.read(runId, "run")
    buf = io.StringIO()
    cols = [
        "runId",
        "decisionId",
        "protocol",
        "method",
        "seed",
        "trial",
        "scenarioId",
        "pairId",
        "verdict",
        "classification",
        "signature",
        "elapsedMs",
        "attempts",
    ]
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    w.writerows(r["cases"])
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=results.csv"},
    )
