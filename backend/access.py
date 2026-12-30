"""One protected jury workspace. Server-side revocable sessions; no tenant claims."""

import hashlib
import hmac
import os
import secrets
import time
from urllib.parse import urlsplit

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from . import config, operations, store

router = APIRouter()
COOKIE = "__Host-crashtest"


def validate():
    if config.PUBLIC:
        from . import demo
        demo.validate()
        return
    if not config.DEPLOYED:
        return
    code = os.getenv("JURY_ACCESS_CODE", "")
    origin = urlsplit(config.PUBLIC_ORIGIN)
    if (
        not config.CLOUD
        or origin.scheme != "https"
        or not origin.hostname
        or origin.path
        or origin.query
        or origin.fragment
        or origin.username
        or len(code) < 24
        or len(config.GATE_KEY) < 32
        or hmac.compare_digest(code, config.GATE_KEY)
        or not config.ROUTER_KEY
        or os.getenv("OPENROUTER_CLOUD_OPT_IN") != "true"
    ):
        raise ValueError(
            "Jury deployment requires HTTPS origin, separate strong access/integration secrets and explicit configured OpenRouter credentials"
        )
    from .budget import caps
    from .router import MODELS

    caps()
    if (
        os.getenv("OPENROUTER_TARGET_MODEL") != config.MODEL_ID
        or os.getenv("OPENROUTER_EXTRACTOR_MODEL") != config.EXTRACTOR
    ):
        raise ValueError(
            "Jury model IDs must be explicitly configured; no default model selection"
        )
    if (
        config.MODEL_ID not in MODELS
        or config.EXTRACTOR not in MODELS
        or not config.DB.is_absolute()
    ):
        raise ValueError(
            "Explicit reviewed cloud models and an absolute durable DATABASE path required"
        )


def fingerprint(value):
    return hashlib.sha256(value.encode()).hexdigest()


def session(req):
    value = req.cookies.get(COOKIE, "")
    if not value or len(value) > 200:
        return None
    with store.connection() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS jury_sessions (token TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires REAL NOT NULL, code_hash TEXT NOT NULL)"
        )
        row = db.execute(
            "SELECT csrf,expires,code_hash FROM jury_sessions WHERE token=?",
            (fingerprint(value),),
        ).fetchone()
    if (
        row
        and row[1] > time.time()
        and hmac.compare_digest(row[2], fingerprint(os.getenv("JURY_ACCESS_CODE", "")))
    ):
        return {"csrf": row[0]}
    return None


def authorize(req):
    if config.PUBLIC:
        from . import demo
        return demo.authorize(req)
    if not config.DEPLOYED:
        return None
    path = req.url.path
    if path in ("/healthz", "/auth/login", "/auth/login.js", "/auth/session") or (
        req.method == "GET" and path.startswith("/assets/")
    ):
        return None
    key = req.headers.get("x-gate-key", "")
    if (
        key
        and config.GATE_KEY
        and hmac.compare_digest(key.encode(), config.GATE_KEY.encode())
    ):
        return None
    s = session(req)
    if not s:
        if req.method == "GET" and "text/html" in req.headers.get("accept", ""):
            return Response(status_code=303, headers={"Location": "/auth/login"})
        return JSONResponse({"detail": "Jury sign-in required."}, 401)
    if req.method not in ("GET", "HEAD", "OPTIONS") and (
        req.headers.get("origin") != config.PUBLIC_ORIGIN
        or not hmac.compare_digest(req.headers.get("x-csrf-token", ""), s["csrf"])
    ):
        return JSONResponse({"detail": "Invalid session CSRF token or origin."}, 403)
    req.state.jury_session = fingerprint(req.cookies[COOKIE])
    return None


@router.get("/auth/session")
def status(req: Request):
    if config.PUBLIC:
        from . import demo
        return demo.bootstrap(req)
    s = session(req) if config.DEPLOYED else None
    return {
        "deployment": config.DEPLOYED,
        "authenticated": bool(s),
        "csrf": s["csrf"] if s else None,
        "workspace": "Shared jury workspace" if s else None,
    }


@router.post("/auth/login")
async def login(req: Request):
    if not config.DEPLOYED:
        return JSONResponse({"detail": "Jury login is disabled locally."}, 404)
    if operations.admit("jury-login:" + req.client.host, "login") or operations.admit(
        "jury-login:global", "login"
    ):
        return JSONResponse(
            {"detail": "Login limit reached."}, 429, headers={"Retry-After": "60"}
        )
    if req.headers.get("origin") != config.PUBLIC_ORIGIN:
        return JSONResponse({"detail": "Invalid origin."}, 403)
    try:
        body = await req.json()
    except ValueError:
        return JSONResponse({"detail": "Invalid login request."}, 400)
    candidate = body.get("code", "") if isinstance(body, dict) else ""
    if not isinstance(candidate, str) or not hmac.compare_digest(
        candidate.encode(), os.getenv("JURY_ACCESS_CODE", "").encode()
    ):
        return JSONResponse({"detail": "Access code not accepted."}, 401)
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with store.connection() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS jury_sessions (token TEXT PRIMARY KEY, csrf TEXT NOT NULL, expires REAL NOT NULL, code_hash TEXT NOT NULL)"
        )
        db.execute("DELETE FROM jury_sessions WHERE expires < ?", (time.time(),))
        db.execute(
            "INSERT INTO jury_sessions VALUES(?,?,?,?)",
            (fingerprint(token), csrf, time.time() + 43200, fingerprint(candidate)),
        )
    res = JSONResponse({"authenticated": True, "csrf": csrf})
    res.set_cookie(
        COOKIE,
        token,
        max_age=43200,
        secure=True,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return res


@router.post("/auth/logout")
def logout(req: Request):
    with store.connection() as db:
        db.execute(
            "DELETE FROM jury_sessions WHERE token=?",
            (fingerprint(req.cookies.get(COOKIE, "")),),
        )
    res = JSONResponse({"authenticated": False})
    res.delete_cookie(COOKIE, secure=True, httponly=True, samesite="strict", path="/")
    return res


@router.get("/auth/login", response_class=HTMLResponse)
def login_page():
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Jury sign-in | CrashTest AI</title><style>body{font:18px system-ui;background:#13283b;color:#fff;max-width:32rem;margin:12vh auto;padding:24px}input,button{font:inherit;display:block;padding:14px;margin:16px 0;width:100%;box-sizing:border-box}button{background:#73e1cd;color:#102636;border:0}a{color:#73e1cd}</style><h1>CrashTest AI</h1><h2>Protected jury workspace</h2><p>All signed-in reviewers share saved requests and evidence. Use synthetic, non-sensitive information only.</p><form id="login"><label for="code">Jury access code</label><input id="code" name="code" type="password" autocomplete="current-password" maxlength="200" required><button>Enter workspace</button><p id="message" role="alert"></p></form><script src="/auth/login.js"></script></html>"""


@router.get("/auth/login.js")
def login_script():
    return Response(
        """document.getElementById('login').addEventListener('submit',async e=>{e.preventDefault();const m=document.getElementById('message');m.textContent='Signing in…';try{const r=await fetch('/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:document.getElementById('code').value})});if(r.ok){location.replace('/');return}const d=await r.json();m.textContent=d.detail||'Sign-in failed.'}catch{m.textContent='Connection unavailable. Try again.'}});""",
        media_type="text/javascript",
    )
