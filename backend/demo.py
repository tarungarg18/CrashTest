"""Login-free, synthetic public demo with anonymous capability cookies and CSRF."""

import hashlib
import hmac
import os
import re
import secrets
import time
from urllib.parse import urlsplit

from fastapi import HTTPException
from fastapi.responses import JSONResponse, Response

from . import config, operations, privacy, store

COOKIE = "__Host-crashtest-demo"
QUESTIONS = (
    "how to start udyam registration",
    "Where can I start Udyam registration?",
    "Is Udyam registration free?",
    "Are document uploads required for Udyam registration?",
    "I am offline. Where can I start Udyam registration?",
    "Where can I renew a passport?",
    "What official starting point can I use to prepare for Udyam?",
)
PAGES = {
    "/demo",
    "/",
    "/live",
    "/overview",
    "/benchmarks",
    "/workflows",
    "/failures",
    "/tests/new",
    "/runs",
    "/evidence",
    "/repair",
}
READS = {
    "/api/status",
    "/api/history",
    "/api/decisions",
    "/api/metrics",
    "/api/runs",
    "/sources",
    "/results.csv",
}
POSTS = {"/v1/jobs/respond", "/v1/jobs/control", "/runs"}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def validate():
    from .budget import caps
    from .router import MODELS

    u = urlsplit(config.PUBLIC_ORIGIN)
    if (
        not config.CLOUD
        or u.scheme != "https"
        or not u.hostname
        or u.path
        or u.query
        or u.fragment
        or u.username
    ):
        raise ValueError(
            "Public deployment requires an explicit HTTPS origin and OpenRouter"
        )
    if os.getenv("OPENROUTER_CLOUD_OPT_IN") != "true" or any(
        os.getenv(k) != m or m not in MODELS
        for k, m in (
            ("OPENROUTER_TARGET_MODEL", config.MODEL_ID),
            ("OPENROUTER_EXTRACTOR_MODEL", config.EXTRACTOR),
        )
    ):
        raise ValueError("Public models and cloud opt-in must be explicit")
    if config.GATE_KEY and len(config.GATE_KEY) < 32:
        raise ValueError(
            "GATE_KEY must be strong or empty to disable privileged integrations"
        )
    if not config.DB.is_absolute():
        raise ValueError("Configure an absolute public demo DATABASE path")
    caps()  # Per-instance accounting; never presented as restart-durable on Free.


def visitor(req):
    token = req.cookies.get(COOKIE, "")
    if not token or len(token) > 100:
        return None
    with store.connection() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS public_visitors (owner TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires REAL NOT NULL, requests INTEGER NOT NULL DEFAULT 0, runs INTEGER NOT NULL DEFAULT 0)"
        )
        row = db.execute(
            "SELECT csrf,expires FROM public_visitors WHERE owner=?", (digest(token),)
        ).fetchone()
    return (
        {"owner": digest(token), "csrf": row[0]}
        if row and row[1] > time.time()
        else None
    )


def bootstrap(req):
    if operations.admit("bootstrap:" + req.client.host, "read") or operations.admit(
        "bootstrap:global", "read"
    ):
        return JSONResponse(
            {"detail": "Demo is busy. Try later."}, 429, headers={"Retry-After": "60"}
        )
    v = visitor(req)
    token = None
    if not v:
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        v = {"owner": digest(token), "csrf": csrf}
        with store.connection() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS public_visitors (owner TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires REAL NOT NULL, requests INTEGER NOT NULL DEFAULT 0, runs INTEGER NOT NULL DEFAULT 0)"
            )
            db.execute(
                "INSERT INTO public_visitors(owner,csrf,expires) VALUES(?,?,?)",
                (v["owner"], csrf, time.time() + 3600),
            )
    result = JSONResponse(
        {
            "deployment": True,
            "publicDemo": True,
            "authenticated": False,
            "csrf": v["csrf"],
            "questions": QUESTIONS,
            "maxProfiles": 2,
            "maxRunCalls": 6,
            "syntheticOnly": True,
            "storage": "Temporary browser-session data; history and local counters can reset on restart. Provider key cap is independent.",
        }
    )
    if token:
        result.set_cookie(
            COOKIE,
            token,
            max_age=3600,
            secure=True,
            httponly=True,
            samesite="strict",
            path="/",
        )
    return result


def authorize(req):
    path, method = req.url.path, req.method
    key = req.headers.get("x-gate-key", "")
    if (
        key
        and config.GATE_KEY
        and hmac.compare_digest(key.encode(), config.GATE_KEY.encode())
    ):
        req.state.demo_owner = None
        return None
    if method == "GET" and (
        path in PAGES
        or path in ("/healthz", "/auth/session", "/api/independent-scores", "/api/demo/recorded-fee")
        or path.startswith("/assets/")
    ):
        return None
    if path in ("/auth/login", "/auth/login.js"):
        return Response(status_code=303, headers={"Location": "/"})
    read = method == "GET" and (
        path in READS
        or re.fullmatch(
            r"/(?:decisions/[^/]+|evidence/[^/]+\.json|api/runs/[^/]+|api/run-metrics/[^/]+|runs/[^/]+(?:/events)?|v1/jobs/[^/]+|v1/job-requests/[^/]+)",
            path,
        )
    )
    mutation = method == "POST" and (
        path in POSTS
        or re.fullmatch(
            r"/(?:v1/jobs/[^/]+/cancel|runs/[^/]+/(?:cancel|replay)|cases/[^/]+/replay)",
            path,
        )
    )
    if (
        method == "GET"
        and "text/html" in req.headers.get("accept", "")
        and re.fullmatch(r"/(?:evidence|repair|runs)/[^/]+", path)
    ):
        return None  # SPA shell only; every data read below still requires ownership.
    if not read and not mutation:
        return JSONResponse(
            {
                "detail": "Operator integration access required; this operation is not public."
            },
            403,
        )
    v = visitor(req)
    if not v:
        return JSONResponse(
            {"detail": "Refresh the demo to start a temporary browser session."}, 401
        )
    if mutation and (
        req.headers.get("origin") != config.PUBLIC_ORIGIN
        or not hmac.compare_digest(req.headers.get("x-csrf-token", ""), v["csrf"])
    ):
        return JSONResponse({"detail": "Invalid demo origin or CSRF token."}, 403)
    req.state.demo_owner = v["owner"]
    req.state.jury_session = v["owner"]
    return None


def public_caller():
    return config.PUBLIC and privacy.owner.get() not in (None, privacy.DENY)


def validate_question(req):
    if (
        req.workflowId != "udyam-readiness"
        or getattr(req, "question", QUESTIONS[0]) not in QUESTIONS
    ):
        raise HTTPException(
            422, "Public demo accepts the listed synthetic Udyam examples only."
        )


def admit(req, *, experiment=False):
    if not public_caller():
        return
    validate_question(req)
    if experiment and (req.profiles > 2 or req.budget > 6 or req.repeats != 1):
        raise HTTPException(
            422, "Public experiments allow at most 2 profiles, 6 calls and one trial."
        )
    field, limit = ("runs", 1) if experiment else ("requests", 5)
    with store.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        cur = db.execute(
            f"UPDATE public_visitors SET {field}={field}+1 WHERE owner=? AND {field}<? AND expires>?",
            (privacy.owner.get(), limit, time.time()),
        )
        if not cur.rowcount:
            raise HTTPException(
                429,
                "This temporary demo session has reached its experiment or AI request limit.",
                headers={"Retry-After": "3600"},
            )
