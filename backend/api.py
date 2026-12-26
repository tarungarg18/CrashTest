import hmac
import json
import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import compiler, gate, lab, provider, sources, store
from . import config as cfg
from .models import Advice, Control, Question

app = FastAPI(title="CrashTest AI", version="3.0")
app.include_router(lab.router)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
requests = defaultdict(deque)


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
    if req.method == "POST":
        origin = req.headers.get("origin")
        if origin and origin != str(req.base_url).rstrip("/"):
            return JSONResponse({"detail": "Invalid origin."}, 403)
        if req.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Use application/json."}, 415)
        if (
            not req.headers.get("content-length", "").isdigit()
            or int(req.headers["content-length"]) > 18000
        ):
            return JSONResponse({"detail": "Request too large."}, 413)
        bucket = requests[req.client.host]
        now = time.monotonic()
        while bucket and bucket[0] < now - 60:
            bucket.popleft()
        if len(bucket) >= 40:
            return JSONResponse({"detail": "40 requests per minute. Try later."}, 429)
        bucket.append(now)
    if (
        cfg.GATE_KEY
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
    response = await call_next(req)
    response.headers.update(
        {
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        }
    )
    return response


def protect(req, origin):
    d, _ = store.once(
        "decision",
        "gate:" + req.requestId,
        {"input": req.model_dump(), "origin": origin},
        lambda: gate.decide(req, origin),
    )
    return JSONResponse(d, 503 if d["verdict"] == "ERROR" else 200)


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
        "model": cfg.MODEL_ID,
        **provider.status(),
        "version": sources.VERSION,
        "maxCalls": cfg.MAX_CALLS,
        "timeout": cfg.TIMEOUT,
    }


@app.get("/api/independent-scores")
def independent_scores():
    reports = []
    for folder in ("original-dev", "access-dev"):
        path = cfg.ROOT / "evaluation" / "v1" / folder / "pending.json"
        if path.is_file():
            reports.append(
                {
                    "file": f"evaluation/v1/{folder}/pending.json",
                    "report": json.loads(path.read_text(encoding="utf8")),
                }
            )
    for filename in ("scored-v1.json", "pending-v1.json"):
        path = cfg.ROOT / "data" / filename
        if path.is_file():
            reports.append(
                {
                    "file": "data/" + filename,
                    "report": json.loads(path.read_text(encoding="utf8")),
                }
            )
            break
    return reports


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
