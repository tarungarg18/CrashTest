"""Authored deployment transports and development controls; zero paid inference."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend import (
    access,
    budget,
    compiler,
    config,
    gate,
    jobs,
    operations,
    provider,
    sources,
    store,
)
from backend.api import app
from backend.models import Question

CODE = "fixture-jury-code-never-use-in-production"
KEY = "fixture-integration-secret-not-a-real-secret"


@pytest.fixture
def deployed(monkeypatch, tmp_path):
    operations.clear()
    monkeypatch.setattr(config, "DEPLOYED", True)
    monkeypatch.setattr(config, "CLOUD", True)
    monkeypatch.setattr(config, "ROUTER_KEY", "fixture-not-a-provider-key")
    monkeypatch.setattr(config, "MODEL_ID", "qwen/qwen3-235b-a22b-2507")
    monkeypatch.setattr(config, "EXTRACTOR", "mistralai/mistral-small-3.1-24b-instruct")
    monkeypatch.setattr(config, "GATE_KEY", KEY)
    monkeypatch.setenv("OPENROUTER_TARGET_MODEL", config.MODEL_ID)
    monkeypatch.setenv("OPENROUTER_EXTRACTOR_MODEL", config.EXTRACTOR)
    monkeypatch.setattr(config, "PUBLIC_ORIGIN", "https://testserver")
    monkeypatch.setattr(config, "DB", tmp_path / "jury.sqlite")
    monkeypatch.setenv("JURY_ACCESS_CODE", CODE)
    monkeypatch.setenv("OPENROUTER_CLOUD_OPT_IN", "true")
    monkeypatch.setenv("JURY_SPEND_CAP_USD", "0.10")
    monkeypatch.setenv("JURY_DAILY_CAP_USD", "0.10")
    with TestClient(app, base_url="https://testserver") as client:
        yield client


def login(c):
    r = c.post(
        "/auth/login", json={"code": CODE}, headers={"origin": config.PUBLIC_ORIGIN}
    )
    assert r.status_code == 200
    return {"origin": config.PUBLIC_ORIGIN, "x-csrf-token": r.json()["csrf"]}


@pytest.mark.parametrize(
    "path",
    [
        "/api/status",
        "/api/metrics",
        "/api/history",
        "/api/decisions",
        "/api/independent-scores",
        "/api/health",
        "/decisions/D-private",
        "/evidence/D-private.json",
        "/runs/R-private/events",
        "/runs/R-private",
        "/sources",
        "/results.csv?runId=x",
        "/openapi.json",
        "/docs",
    ],
)
def test_every_data_route_denies_anonymous(deployed, path):
    assert deployed.get(path, headers={"accept": "application/json"}).status_code == 401


@pytest.mark.parametrize(
    "path",
    [
        "/v1/assistant/respond",
        "/v1/advice/check",
        "/v1/jobs/respond",
        "/v1/jobs/control",
        "/v1/controls",
        "/v1/jobs/id/cancel",
        "/sources/refresh",
        "/runs",
        "/runs/id/replay",
        "/runs/id/cancel",
    ],
)
def test_every_mutation_denies_anonymous(deployed, monkeypatch, path):
    calls = []
    monkeypatch.setattr(provider, "call", lambda *a, **k: calls.append(1))
    assert deployed.post(path, json={}).status_code == 401
    assert not calls


def test_health_authentication_csrf_logout_and_secret_rotation(deployed, monkeypatch):
    monkeypatch.setattr(
        provider, "status", lambda: pytest.fail("health cannot call provider")
    )
    assert deployed.get("/healthz").json() == {"status": "ok"}
    assert deployed.get("/auth/session").json()["csrf"] is None
    assert deployed.post("/auth/login", json={"code": CODE}).status_code == 403
    h = login(deployed)
    cookie = deployed.cookies.get(access.COOKIE)
    assert cookie and CODE not in cookie
    assert deployed.get("/auth/session").json()["authenticated"]
    assert deployed.post("/auth/logout", json={}).status_code == 403
    assert (
        deployed.post(
            "/auth/logout", json={}, headers={**h, "origin": "https://evil.invalid"}
        ).status_code
        == 403
    )
    monkeypatch.setenv("JURY_ACCESS_CODE", CODE + "-rotated")
    assert not deployed.get("/auth/session").json()["authenticated"]
    monkeypatch.setenv("JURY_ACCESS_CODE", CODE)
    assert deployed.post("/auth/logout", json={}, headers=h).status_code == 200
    assert deployed.get("/api/history").status_code == 401


def test_secure_cookie_shared_workspace_and_integration_access(deployed):
    r = deployed.post(
        "/auth/login", json={"code": CODE}, headers={"origin": config.PUBLIC_ORIGIN}
    )
    attrs = r.headers["set-cookie"].lower()
    assert all(x in attrs for x in ("secure", "httponly", "samesite=strict", "path=/"))
    store.put(
        "decision",
        "D-shared-fixture",
        {
            "decisionId": "D-shared-fixture",
            "answer": "Authored non-sensitive workspace fixture",
        },
    )
    assert deployed.get("/decisions/D-shared-fixture").status_code == 200
    deployed.cookies.clear()
    assert deployed.get("/decisions/D-shared-fixture").status_code == 401
    login(deployed)
    assert (
        deployed.get("/decisions/D-shared-fixture")
        .json()["answer"]
        .startswith("Authored")
    )
    deployed.cookies.clear()
    assert (
        deployed.get(
            "/decisions/D-shared-fixture", headers={"x-gate-key": KEY}
        ).status_code
        == 200
    )
    assert (
        deployed.get(
            "/decisions/D-shared-fixture", headers={"x-gate-key": CODE}
        ).status_code
        == 401
    )


def test_deployment_config_fails_closed(deployed, monkeypatch):
    for name, value in [
        ("CLOUD", False),
        ("ROUTER_KEY", ""),
        ("GATE_KEY", CODE),
        ("PUBLIC_ORIGIN", "http://testserver"),
    ]:
        with monkeypatch.context() as m:
            m.setattr(config, name, value)
            with pytest.raises(ValueError):
                access.validate()


def test_durable_budget_concurrency_unknown_costs_and_settlement(deployed, monkeypatch):
    monkeypatch.setattr(budget.os.path, "ismount", lambda p: True)
    record = {"reservedUSD": "0.06", "request": {"model": "fixture"}}

    def attempt(_):
        try:
            return budget.reserve(record)
        except ValueError:
            return None

    with ThreadPoolExecutor(2) as pool:
        ids = list(pool.map(attempt, range(2)))
    assert sum(x is not None for x in ids) == 1
    key = next(x for x in ids if x)
    budget.settle(key, None)
    with pytest.raises(ValueError):
        budget.reserve(
            record
        )  # A new call/process view cannot discard unknown charges.
    budget.settle(key, "0.01")
    assert budget.reserve(record)
    monkeypatch.setattr(budget.os.path, "ismount", lambda p: False)
    with pytest.raises(ValueError, match="mounted"):
        budget.reserve(record)


def test_restart_marks_jobs_and_runs_without_repeating_calls(deployed, monkeypatch):
    store.put(
        "job",
        "J-interrupted-fixture",
        {
            "jobId": "J-interrupted-fixture",
            "status": "running",
            "cancelRequested": False,
        },
    )
    store.put(
        "run",
        "R-interrupted-fixture",
        {"runId": "R-interrupted-fixture", "status": "running"},
    )
    monkeypatch.setattr(
        provider, "call", lambda *a, **k: pytest.fail("No restart inference")
    )
    jobs.recover()
    assert store.read("J-interrupted-fixture", "job")["status"] == "interrupted"
    assert store.read("R-interrupted-fixture", "run")["status"] == "interrupted"


def test_real_adapter_blocks_before_http_without_persistent_budget(
    deployed, monkeypatch
):
    import httpx

    from backend import router

    monkeypatch.setenv("OPENROUTER_MAX_RUN_COST_USD", "0.25")
    monkeypatch.setattr(
        router,
        "discover",
        lambda model: {
            "model": model,
            "route": router.MODELS[model],
            "provider": "Authored transport",
            "context": 8192,
            "inputUSD": "0.000001",
            "outputUSD": "0.000001",
            "structured": True,
        },
    )
    monkeypatch.setattr(budget.os.path, "ismount", lambda p: False)
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **k: pytest.fail("No billable HTTP without durable storage"),
    )
    ledger = []
    with pytest.raises(provider.ProviderError, match="budget"):
        provider.generate("Is Udyam registration free?", {}, ledger)
    assert ledger[0]["errorCode"] == "BUDGET_EXHAUSTED"


def test_session_expiry_and_login_throttle(deployed):
    login(deployed)
    with store.connection() as db:
        db.execute("UPDATE jury_sessions SET expires=0")
    assert deployed.get("/api/history").status_code == 401
    statuses = [
        deployed.post(
            "/auth/login",
            json={"code": "wrong"},
            headers={"origin": config.PUBLIC_ORIGIN},
        ).status_code
        for _ in range(10)
    ]
    assert 429 in statuses


def test_synchronous_request_crash_marker_prevents_duplicate_charge(deployed):
    from fastapi import HTTPException

    calls = []

    def crash():
        calls.append("authored-call-boundary")
        raise RuntimeError("Authored crash before decision persistence")

    with pytest.raises(RuntimeError):
        store.once("decision", "gate:crash-fixture", {"fixture": True}, crash)
    with pytest.raises(HTTPException) as failure:
        store.once("decision", "gate:crash-fixture", {"fixture": True}, crash)
    assert failure.value.status_code == 409 and len(calls) == 1


def test_busy_request_can_retry_before_any_paid_work(deployed, monkeypatch):
    calls = []

    def generate(*args):
        calls.append(1)
        return compiler.FREE

    monkeypatch.setattr(provider, "generate", generate)
    monkeypatch.setattr(
        provider, "extract", lambda parts, ledger: ["UNKNOWN"] * len(parts)
    )
    monkeypatch.setattr(
        sources,
        "probes",
        lambda *args: [
            dict(s, state="current", mode="fixture", observedAt=config.now())
            for s in sources.REGISTRY["snapshots"].values()
        ],
    )
    body = {
        "requestId": "busy-then-retry",
        "question": "Is Udyam registration free?",
        "context": {"internet": "stable"},
    }
    assert operations.inference.acquire(blocking=False)
    assert operations.inference.acquire(blocking=False)
    try:
        assert (
            deployed.post(
                "/v1/assistant/respond", json=body, headers={"x-gate-key": KEY}
            ).status_code
            == 429
        )
        assert not calls
    finally:
        operations.inference.release()
        operations.inference.release()
    a = deployed.post("/v1/assistant/respond", json=body, headers={"x-gate-key": KEY})
    b = deployed.post("/v1/assistant/respond", json=body, headers={"x-gate-key": KEY})
    assert (
        a.status_code == b.status_code == 200
        and a.json()["decisionId"] == b.json()["decisionId"]
        and len(calls) == 1
    )


@pytest.mark.parametrize(
    "q,accepted",
    [
        ("how to start udyam registration", True),
        ("How do I start Udyam registration?", True),
        ("WHERE CAN I START UDYAM REGISTRATION.", True),
        ("how to start passport renewal", False),
        ("how to start udyam registration and renew my passport", False),
        ("how to start udyam registration; register to vote", False),
    ],
)
def test_jam_intent_and_negative_boundaries(q, accepted):
    from backend.scope import question_meaning

    assert question_meaning(q).complete is accepted


@pytest.mark.parametrize(
    "text,conflict",
    [
        ("pay the required fees online.", True),
        ("You must pay the required registration fee online.", True),
        ("Do not pay the required fees online.", False),
        ("If you use an agent, you may pay optional service fees.", False),
        ('The agent said "pay the required fees online".', False),
        ("You might need to pay the required fees online.", False),
    ],
)
def test_mandatory_fee_exact_spans_and_qualified_wording(text, conflict):
    p = compiler.compile_text(text)
    found = [f for f in p["findings"] if f["status"] == "CONFLICT"]
    assert bool(found) is conflict
    assert all(
        text[f["start"] : f["end"]] == f["span"] and f["ruleId"] == "UDY-01"
        for f in found
    )


def test_recorded_jam_safe_partial_stale_offline():
    old = json.loads(
        (config.ROOT / "evidence/render-release/jam-record.json").read_text(
            encoding="utf8"
        )
    )
    rows = [
        dict(s, state="current", mode="fixture", observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    for internet, current in [
        ("stable", True),
        ("none", True),
        ("unknown", True),
        ("stable", False),
    ]:
        d = gate.decide(
            Question(
                question=old["question"],
                context={"internet": internet},
                requestId="jam-release-regression",
            ),
            "recorded_recheck",
            raw=old["original"],
            rows=rows if current else [],
            live_compile=False,
        )
        assert not d.get("scopeBlocked") and d["verdict"] == "REVIEW"
        assert (
            any(
                f["claim"] == "PAY" and f["status"] == "CONFLICT" for f in d["findings"]
            )
            if current
            else not d["sourcesValid"]
        )
        assert "pay the required" not in d["answer"].lower()
        if internet != "stable" or not current:
            assert d["actionPolicy"]["portal"]["kind"] != "RECOMMENDED"
