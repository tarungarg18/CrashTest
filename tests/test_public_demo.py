"""Public-mode security transports and authored controls. No paid requests."""

import time
import uuid

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import api as http_api
from backend import (
    config,
    demo,
    gate,
    lab,
    operations,
    privacy,
    provider,
    router,
    store,
)
from backend.api import app

KEY = "fixture-operator-secret-never-use-in-production"


@pytest.fixture
def public(monkeypatch, tmp_path):
    operations.clear()
    shell = tmp_path / "site"
    shell.mkdir()
    (shell / "index.html").write_text(
        "<html><body>Authored static-shell fixture</body></html>", encoding="utf8"
    )
    monkeypatch.setattr(http_api, "dist", shell)
    for k, v in {
        "PUBLIC": True,
        "DEPLOYED": True,
        "CLOUD": True,
        "ROUTER_KEY": "fixture-not-a-provider-key",
        "GATE_KEY": KEY,
        "MODEL_ID": "qwen/qwen3-235b-a22b-2507",
        "EXTRACTOR": "mistralai/mistral-small-3.1-24b-instruct",
        "PUBLIC_ORIGIN": "https://testserver",
        "DB": tmp_path / "public.sqlite",
    }.items():
        monkeypatch.setattr(config, k, v)
    for k, v in {
        "OPENROUTER_TARGET_MODEL": config.MODEL_ID,
        "OPENROUTER_EXTRACTOR_MODEL": config.EXTRACTOR,
        "OPENROUTER_CLOUD_OPT_IN": "true",
        "JURY_SPEND_CAP_USD": "1",
        "JURY_DAILY_CAP_USD": "1",
    }.items():
        monkeypatch.setenv(k, v)
    for group in operations.LIMITS:
        monkeypatch.setenv("RATE_" + group.upper(), "10000")

    def decide(req, origin, on_stage=None):
        if on_stage:
            on_stage("target_model", "completed")
        return {
            "decisionId": "D-" + uuid.uuid4().hex,
            "at": config.now(),
            "question": req.question,
            "verdict": "REVIEW",
            "answer": "Authored test, no inference",
            "origin": "authored_control",
            "calls": [],
            "context": req.context.model_dump(),
            "ruleVersion": "authored-fixture",
        }

    monkeypatch.setattr(gate, "decide", decide)
    with TestClient(app, base_url="https://testserver") as c:
        yield c


def start(c):
    response = c.get("/auth/session")
    assert response.status_code == 200
    assert response.json()["publicDemo"] and not response.json()["authenticated"]
    assert all(
        a in response.headers.get("set-cookie", "").lower()
        for a in ("secure", "httponly", "samesite=strict")
    )
    return {"origin": config.PUBLIC_ORIGIN, "x-csrf-token": response.json()["csrf"]}


def finish(c, job):
    for _ in range(100):
        result = c.get("/v1/jobs/" + job).json()
        if result["status"] in ("complete", "error"):
            assert result["status"] == "complete", result
            return result["decisionId"]
        time.sleep(0.01)
    pytest.fail("Worker did not complete")


def test_public_flow_ownership_idempotency_and_legacy_data(public):
    c = public
    assert c.get("/").status_code == 200
    assert c.get("/api/history").status_code == 401
    with privacy.scope(None):
        store.put(
            "decision",
            "D-historical",
            {"decisionId": "D-historical", "answer": "private"},
        )
    h = start(c)
    body = {"requestId": "same-development-id", "question": demo.QUESTIONS[0]}
    first = c.post("/v1/jobs/respond", json=body, headers=h)
    assert first.status_code == 202, first.text
    j = first.json()["jobId"]
    d = finish(c, j)
    assert c.get("/decisions/" + d).status_code == 200
    assert c.post("/v1/jobs/respond", json=body, headers=h).json()["jobId"] == j
    assert c.get("/decisions/D-historical").status_code == 404
    assert c.get("/api/history").json()["total"] == 1
    c.cookies.clear()
    other = start(c)
    for path in (
        "/decisions/" + d,
        "/evidence/" + d + ".json",
        "/v1/jobs/" + j,
        "/v1/job-requests/same-development-id",
    ):
        assert c.get(path).status_code == 404, path
    assert c.get("/api/history").json()["total"] == 0
    assert (
        c.post("/v1/jobs/" + j + "/cancel", json={}, headers=other).status_code == 404
    )
    second = c.post("/v1/jobs/respond", json=body, headers=other)
    assert second.status_code == 202 and second.json()["jobId"] != j
    finish(c, second.json()["jobId"])
    assert (
        c.get("/decisions/D-historical", headers={"x-gate-key": KEY}).status_code == 200
    )


@pytest.mark.parametrize(
    "path",
    [
        "/sources/refresh",
        "/v1/advice/check",
        "/v1/assistant/respond",
        "/v1/jobs/check",
        "/cases/D-private/repair",
        "/cases/D-private/minimize",
    ],
)
def test_privileged_mutations_blocked(public, path):
    h = start(public)
    assert public.post(path, json={}, headers=h).status_code == 403


@pytest.mark.parametrize(
    "path", ["/api/health", "/openapi.json", "/docs", "/settings", "/integrations"]
)
def test_administration_is_not_public(public, path):
    start(public)
    assert public.get(path).status_code == 403


def test_csrf_synthetic_input_size_and_session_quota(public):
    c = public
    h = start(c)
    body = {"requestId": "csrf", "question": demo.QUESTIONS[0]}
    assert c.post("/v1/jobs/respond", json=body).status_code == 403
    assert (
        c.post(
            "/v1/jobs/respond",
            json=body,
            headers={**h, "origin": "https://evil.invalid"},
        ).status_code
        == 403
    )
    assert (
        c.post(
            "/v1/jobs/respond",
            json={**body, "question": "My private custom request"},
            headers=h,
        ).status_code
        == 422
    )
    assert (
        c.post(
            "/v1/jobs/respond",
            content=" " * 18001,
            headers={**h, "content-type": "application/json"},
        ).status_code
        == 413
    )
    assert (
        c.post(
            "/v1/jobs/respond",
            content=" " * 18001,
            headers={**h, "content-type": "application/json", "content-length": "1"},
        ).status_code
        == 413
    )
    with store.connection() as db:
        db.execute("UPDATE public_visitors SET requests=5")
    assert c.post("/v1/jobs/respond", json=body, headers=h).status_code == 429


def test_missing_scope_and_cross_owner_metrics(public):
    with pytest.raises(HTTPException):
        store.put("decision", "D-no-owner", {})
    with pytest.raises(HTTPException):
        store.once(
            "decision",
            "missing-scope",
            {},
            lambda: pytest.fail("Must not start paid work without ownership"),
        )
    with privacy.scope("a"):
        store.put("decision", "D-a", {"decisionId": "D-a"})
        assert len(store.items()) == 1
    with privacy.scope("b"):
        assert (
            store.items() == []
            and store.metric_rows() == []
            and store.page()["total"] == 0
        )
        with pytest.raises(HTTPException):
            store.read("D-a")


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"limit": None},
        {"limit": 0, "limit_remaining": 0},
        {"limit": 5, "limit_remaining": 1},
        {"limit": 1, "limit_remaining": 1, "limit_reset": "daily"},
        {"limit": 1, "limit_remaining": 0},
    ],
)
def test_uncapped_exhausted_or_resetting_provider_key_blocks(public, monkeypatch, data):
    monkeypatch.setattr(
        router.httpx, "get", lambda *a, **k: httpx.Response(200, json={"data": data})
    )
    with pytest.raises(router.Blocked):
        router.key_limits()


def test_bounded_key_read_only_metadata(public, monkeypatch):
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return httpx.Response(
            200,
            json={
                "data": {
                    "limit": 1,
                    "limit_remaining": 0.5,
                    "limit_reset": None,
                    "usage": 0.5,
                    "label": "private",
                }
            },
        )

    monkeypatch.setattr(router.httpx, "get", get)
    assert router.key_limits() == {
        "limit": 1,
        "limit_remaining": 0.5,
        "limit_reset": None,
        "usage": 0.5,
    }
    assert calls == [router.BASE + "/key"]


def test_public_experiment_bounds_quota_and_worker_context(public, monkeypatch):
    h = start(public)
    monkeypatch.setenv("OPENROUTER_ALLOW_LAB", "true")
    ep = {"inputUSD": "0", "outputUSD": "0", "context": 8192}
    monkeypatch.setattr(router, "preflight", lambda: (1, ep, ep))

    def execute(run, req):
        store.put(
            "decision",
            "D-worker",
            {
                "decisionId": "D-worker",
                "origin": "authored_control",
                "context": {"language": "English"},
                "ruleVersion": "fixture",
            },
        )
        run["cases"] = ["D-worker"]
        run["status"] = "complete"
        store.update_run(run)

    monkeypatch.setattr(lab, "execute_run", execute)
    body = {
        "requestId": "bounded-run",
        "question": demo.QUESTIONS[0],
        "profiles": 2,
        "budget": 3,
        "repeats": 1,
    }
    base = {
        "internet": "stable",
        "moneyPaise": 10000,
        "timeMinutes": 180,
        "transport": True,
        "support": True,
        "documents": True,
        "printer": True,
        "language": "English",
    }
    body.update(context=base, variant={**base, "internet": "none"})
    for extra in ({"profiles": 3}, {"budget": 7}, {"repeats": 2}):
        assert (
            public.post("/runs", json={**body, **extra}, headers=h).status_code == 422
        )
    r = public.post("/runs", json=body, headers=h)
    assert r.status_code == 202, r.text
    run = r.json()["runId"]
    for _ in range(100):
        if public.get("/decisions/D-worker").status_code == 200:
            break
        time.sleep(0.01)
    assert public.get("/decisions/D-worker").status_code == 200
    assert public.post("/runs", json=body, headers=h).json()["runId"] == run
    assert (
        public.post(
            "/runs", json={**body, "requestId": "second-run"}, headers=h
        ).status_code
        == 429
    )
    public.cookies.clear()
    start(public)
    assert public.get("/api/runs/" + run).status_code == 404
    assert public.get("/decisions/D-worker").status_code == 404


def test_actual_provider_402_transport_is_safe(public, monkeypatch):
    monkeypatch.setattr(router, "prepare", lambda *a, **k: {"reservedUSD": "0.01"})
    monkeypatch.setattr(
        provider.httpx,
        "post",
        lambda *a, **k: httpx.Response(
            402, json={"error": {"message": "private-provider-debug-secret"}}
        ),
    )
    ledger = []
    with pytest.raises(provider.ProviderError, match="credits") as exc:
        provider.call([], ledger)
    assert "HTTP 402" in str(exc.value)
    assert "private-provider-debug-secret" not in str(exc.value)
    assert ledger[0]["status"] == 402 and "private-provider-debug-secret" not in str(
        ledger
    )
