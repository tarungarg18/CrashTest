import hmac
import json
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from decimal import Decimal
from urllib.parse import urlsplit

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import (
    access,
    compiler,
    gate,
    jobs,
    lab,
    operations,
    privacy,
    provider,
    reports,
    showcase,
    sources,
    store,
)
from . import config as cfg
from .models import Advice, Control, Question


@asynccontextmanager
async def lifespan(app):
    access.validate()
    with privacy.scope(None):
        jobs.recover()
    yield


app = FastAPI(title="CrashTest AI", version="3.0", lifespan=lifespan)
app.include_router(lab.router)
app.include_router(jobs.router)
app.include_router(access.router)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    + ([urlsplit(cfg.PUBLIC_ORIGIN).hostname] if cfg.DEPLOYED else []),
)
requests = operations.buckets


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {
            "detail": "Check the required fields and remove identifiers, credentials or invalid values."
        },
        422,
    )


@app.middleware("http")
async def limits(req: Request, call_next):
    path = req.url.path
    if path == "/healthz" and req.method == "GET":
        return await call_next(req)
    denied = access.authorize(req)
    if denied:
        return denied
    if req.method == "POST":
        origin = req.headers.get("origin")
        if origin and origin != (
            cfg.PUBLIC_ORIGIN if cfg.DEPLOYED else str(req.base_url).rstrip("/")
        ):
            return JSONResponse({"detail": "Invalid origin."}, 403)
        if req.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Use application/json."}, 415)
        if (
            not req.headers.get("content-length", "").isdigit()
            or int(req.headers["content-length"]) > 18000
        ):
            return JSONResponse({"detail": "Request too large."}, 413)
        if len(await req.body()) > 18000:
            return JSONResponse({"detail": "Request too large."}, 413)
    group = operations.policy(req.method, path)
    limited = (
        req.method != "GET"
        or path.startswith(("/api/", "/v1/", "/decisions/", "/sources", "/runs/"))
        or path.endswith((".json", ".csv"))
    )
    wait = operations.admit(req.client.host, group) if limited else None
    if cfg.DEPLOYED and limited:
        wait = wait or operations.admit("jury-global", group)
        if getattr(req.state, "jury_session", None):
            wait = wait or operations.admit("session:" + req.state.jury_session, group)
    if wait:
        return JSONResponse(
            {
                "detail": "Request limit reached. Wait before retrying.",
                "code": "RATE_LIMITED",
                "retryAfter": wait,
            },
            429,
            headers={"Retry-After": str(wait)},
        )
    if (
        not cfg.DEPLOYED
        and cfg.GATE_KEY
        and (
            req.method != "GET"
            or path.startswith(
                ("/api/", "/decisions/", "/v1/", "/sources", "/results.csv")
            )
            or path.startswith("/runs/")
            and (
                "text/html" not in req.headers.get("accept", "")
                or path.endswith("/events")
            )
            or path.endswith(".json")
        )
        and not hmac.compare_digest(
            req.headers.get("x-gate-key", "").encode(), cfg.GATE_KEY.encode()
        )
    ):
        return JSONResponse({"detail": "Gate key required."}, 401)
    with privacy.scope(getattr(req.state, "demo_owner", privacy.DENY)):
        return await call_next(req)


@app.middleware("http")
async def observe(req: Request, call_next):
    start = time.monotonic()
    correlation = uuid.uuid4().hex
    group = operations.policy(req.method, req.url.path)
    try:
        response = await call_next(req)
    except Exception:  # noqa: BLE001 -- avoid exposing request data through unhandled errors
        response = JSONResponse(
            {
                "detail": "Local service failure. Check the service and reconcile active work.",
                "code": "INTERNAL_ERROR",
            },
            500,
        )
    elapsed = round((time.monotonic() - start) * 1000)
    operations.observed(response.status_code, elapsed)
    operations.log.info(
        json.dumps(
            {
                "event": "http",
                "requestId": correlation,
                "category": group,
                "method": req.method,
                "status": response.status_code,
                "elapsedMs": elapsed,
            }
        )
    )
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "X-Request-ID": correlation,
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


def protect(req, origin):
    # Refuse busy work before writing a durable inference-intent marker.
    with operations.capacity(operations.inference, "synchronous"):
        d, _ = store.once(
            "decision",
            "gate:" + req.requestId,
            {"input": req.model_dump(), "origin": origin},
            lambda: gate.decide(req, origin),
        )
    return JSONResponse(d, 503 if d["verdict"] == "ERROR" else 200)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/demo/recorded-fee")
def recorded_fee():
    return showcase.recorded_fee()


@app.post("/v1/advice/check")
def advice(req: Advice):
    return protect(req, "external")


@app.post("/v1/assistant/respond")
def assistant(req: Question):
    return protect(req, "live_app")


@app.post("/v1/controls")
def control(req: Control):
    return protect(req, "authored_control")


@app.get("/decisions/{key}")
def decision(key: str):
    return store.read(key)


@app.get("/evidence/{key}.json")
def evidence(key: str):
    d = store.read(key)
    return JSONResponse(
        d,
        headers={
            "Content-Disposition": f'attachment; filename="{d["decisionId"]}.json"'
        },
    )


@app.get("/sources")
def registry():
    return {**sources.REGISTRY, "observations": sources.probes()}


@app.post("/sources/refresh")
def refresh():
    return {**sources.REGISTRY, "observations": sources.probes(True)}


@app.get("/api/status")
def status():
    return {
        "appRevision": cfg.revision(),
        "releaseCommit": os.getenv("RENDER_GIT_COMMIT")
        if re.fullmatch(r"[a-f0-9]{40}", os.getenv("RENDER_GIT_COMMIT", ""))
        else None,
        "model": cfg.MODEL_ID,
        **operations.metadata(
            "provider",
            (cfg.PROVIDER, cfg.MODEL_ID, id(provider.status)),
            provider.status,
        ),
        "version": sources.VERSION,
        "maxCalls": min(6, cfg.MAX_CALLS) if cfg.PUBLIC else cfg.MAX_CALLS,
        "timeout": cfg.TIMEOUT,
    }


@app.get("/api/health")
def health():
    observations = sources.cache
    recent = store.page(limit=25)["items"]
    calls = [c for d in recent for c in d.get("calls", [])]
    priced = [c["costUSD"] for c in calls if c.get("costUSD") is not None]
    return {
        "backend": "available",
        **operations.health(),
        "sources": [
            {k: r.get(k) for k in ("sourceId", "state", "observedAt", "status", "mode")}
            for r in observations
        ],
        "recentDecisionSample": len(recent),
        "providerCallsInSample": len(calls),
        "reportedCostUSD": str(sum(Decimal(str(v)) for v in priced))
        if priced
        else None,
        "unpricedCallsInSample": len(calls) - len(priced),
    }


@app.get("/api/history")
def history(
    kind: str = Query("decision", pattern="^(decision|run)$"),
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0, le=100000),
    verdict: str | None = Query(None, max_length=20),
    origin: str | None = Query(None, max_length=40),
    query: str | None = Query(None, max_length=120),
):
    result = store.page(kind, limit, offset, verdict, origin, query)
    for row in result["items"]:
        # Summary endpoint deliberately omits prompts, raw advice and calls.
        row_keys = (
            "decisionId",
            "runId",
            "at",
            "origin",
            "verdict",
            "status",
            "model",
            "elapsedMs",
            "ruleVersion",
            "appRevision",
        )
        summary = {k: row[k] for k in row_keys if k in row}
        if kind == "decision":
            summary["cohort"] = lab.population(row)
            summary["compatible"] = (
                row.get("compiled", {}).get("compilerVersion") == compiler.VERSION
                and row.get("ruleVersion") == sources.VERSION
            )
            summary["targetResponded"] = any(
                c.get("role") == "target" and c.get("output")
                for c in row.get("calls", [])
            )
            summary["confirmedProblem"] = row.get("modeled", {}).get(
                "classification"
            ) == "AVOIDABLE" or (
                bool(row.get("sourcesValid"))
                and any(f.get("status") == "CONFLICT" for f in row.get("findings", []))
            )
        else:
            summary["profiles"] = len(row.get("cases", []))
            summary["protocol"] = row.get("config", {}).get("protocol")
            summary["method"] = row.get("config", {}).get("method")
        row.clear()
        row.update(summary)
    return result


@app.get("/api/independent-scores")
def independent_scores():
    return reports.available(
        cfg.ROOT, cfg.ROOT / "__no_private_reports" if cfg.PUBLIC else None
    )


@app.get("/api/decisions")
def decisions():
    return [
        {
            "cohort": lab.population(d),
            "parentId": d.get("parentId"),
            "targetResponded": any(
                c.get("role") == "target" and c.get("output")
                for c in d.get("calls", [])
            ),
            "confirmedProblem": d.get("modeled", {}).get("classification")
            == "AVOIDABLE"
            or (
                bool(d.get("sourcesValid"))
                and any(f.get("status") == "CONFLICT" for f in d.get("findings", []))
            ),
            "compatible": d.get("compiled", {}).get("compilerVersion")
            == compiler.VERSION
            and d["ruleVersion"] == sources.VERSION,
            **{
                k: d.get(k)
                for k in [
                    "decisionId",
                    "verdict",
                    "origin",
                    "elapsedMs",
                    "at",
                    "model",
                    "ruleVersion",
                ]
            },
        }
        for d in store.items()
    ]


dist = cfg.ROOT / "frontend/dist"
if (dist / "assets").exists():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def site(path: str):
    return (
        FileResponse(dist / "index.html")
        if (dist / "index.html").exists()
        else Response("Build frontend first.", 503)
    )
