import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend import config, jobs, lab, operations, provider, sources, store
from backend.api import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    operations.clear()
    monkeypatch.setattr(config, "DB", tmp_path / "operations.sqlite")
    monkeypatch.setattr(config, "GATE_KEY", "")
    monkeypatch.setattr(
        provider, "extract", lambda parts, ledger: ["UNKNOWN"] * len(parts)
    )
    monkeypatch.setattr(
        sources,
        "probes",
        lambda *a: [
            dict(s, observedAt=config.now(), state="current", mode="fixture")
            for s in sources.REGISTRY["snapshots"].values()
        ],
    )
    with TestClient(app) as c:
        yield c


def wait(client, key):
    for _ in range(200):
        r = client.get("/v1/jobs/" + key).json()
        if r["status"] in jobs.TERMINAL:
            return r
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def test_job_duplicate_and_stages(client, monkeypatch):
    calls = []

    def generate(question, context, ledger):
        calls.append(question)
        return "Udyam registration is free."

    monkeypatch.setattr(provider, "generate", generate)
    body = {"requestId": "duplicate-job", "question": "Is Udyam registration free?"}
    a = client.post("/v1/jobs/respond", json=body).json()
    b = client.post("/v1/jobs/respond", json=body).json()
    assert a["jobId"] == b["jobId"]
    result = wait(client, a["jobId"])
    assert len(calls) == 1
    assert (
        result["status"] == "complete"
        and result["events"][-1]["stage"] == "decision_persisted"
    )
    assert client.get("/v1/job-requests/duplicate-job").json()["jobId"] == a["jobId"]
    assert (
        client.post("/v1/jobs/respond", json={**body, "question": "Where?"}).status_code
        == 409
    )
    decision = client.get("/decisions/" + result["decisionId"]).json()
    assert decision["verdict"] == "PASS"
    assert not any("output" in event for event in result["events"])


def test_cancel_and_bounded_queue(client, monkeypatch):
    entered = threading.Event()
    release = threading.Event()

    def generate(*a):
        entered.set()
        assert release.wait(5)
        return "Udyam registration is free."

    monkeypatch.setattr(provider, "generate", generate)
    try:
        a = client.post(
            "/v1/jobs/respond",
            json={"requestId": "blocked-1", "question": "Is registration free?"},
        ).json()
        assert entered.wait(2)
        b = client.post(
            "/v1/jobs/respond",
            json={"requestId": "blocked-2", "question": "Is registration free?"},
        ).json()
        rejected = client.post(
            "/v1/jobs/respond",
            json={"requestId": "blocked-3", "question": "Is registration free?"},
        )
        assert rejected.status_code == 429 and rejected.headers["retry-after"] == "2"
        assert client.post("/v1/jobs/" + a["jobId"] + "/cancel", json={}).json()[
            "cancelRequested"
        ]
    finally:
        release.set()
    assert wait(client, a["jobId"])["status"] == "canceled"
    wait(client, b["jobId"])


def test_rate_bounds_expiry_and_threads(monkeypatch):
    operations.clear()
    monkeypatch.setenv("RATE_GENERATE", "2")
    with ThreadPoolExecutor(8) as pool:
        results = list(
            pool.map(lambda _: operations.admit("local", "generate", now=10), range(12))
        )
    assert results.count(None) == 2
    assert operations.admit("local", "generate", now=71) is None
    for i in range(1100):
        operations.admit(str(i), "read", now=72)
    assert len(operations.buckets) <= operations.MAX_BUCKETS
    operations.clear()


def test_retry_after_and_auth(client, monkeypatch):
    monkeypatch.setenv("RATE_VERIFY", "1")
    assert (
        client.post(
            "/v1/advice/check",
            json={"advice": "Registration is free.", "requestId": "once"},
        ).status_code
        == 200
    )
    r = client.post("/v1/advice/check", json={})
    assert (
        r.status_code == 429
        and r.json()["code"] == "RATE_LIMITED"
        and r.headers["retry-after"]
    )
    operations.clear()
    monkeypatch.setattr(config, "GATE_KEY", "private")
    assert client.get("/v1/jobs/fake").status_code == 401
    assert client.get("/api/health").status_code == 401


def test_pagination_migration_wal_and_summary(client):
    for i in range(32):
        store.put(
            "decision",
            "D-" + str(i),
            {
                "decisionId": "D-" + str(i),
                "at": "2027-01-01",
                "verdict": "REVIEW",
                "origin": "fixture",
                "model": None,
                "ruleVersion": "udyam-v1",
                "context": {"language": "English"},
                "calls": [],
                "secretDetail": "omit",
            },
        )
    first = client.get("/api/history?limit=20").json()
    second = client.get("/api/history?limit=20&offset=20").json()
    assert (
        len(first["items"]) == 20
        and len(second["items"]) == 12
        and first["total"] == 32
    )
    assert not (
        {x["decisionId"] for x in first["items"]}
        & {x["decisionId"] for x in second["items"]}
    )
    assert "secretDetail" not in str(first)
    assert client.get("/api/history?limit=101").status_code == 422
    assert client.get("/api/history?origin=missing").json()["total"] == 0
    with store.connection() as db:
        assert db.execute("pragma journal_mode").fetchone()[0] == "wal"
    assert store.read("D-0")["secretDetail"] == "omit"


def test_recover_interrupted(client):
    store.put("job", "J-old", {"jobId": "J-old", "status": "running"})
    jobs.recover()
    assert store.read("J-old", "job")["status"] == "interrupted"


def test_metadata_cache_is_not_source_authorization(monkeypatch):
    calls = []
    first = operations.metadata(
        "test-cache", 1, lambda: calls.append(1) or {"status": "old"}
    )
    assert operations.metadata("test-cache", 1, lambda: None) == first
    assert (
        operations.metadata("test-cache", 2, lambda: {"status": "new"})["status"]
        == "new"
    )
    assert calls == [1]


def test_failed_job_insert_releases_admission(client, monkeypatch):
    original = store.put

    def fail(kind, *args, **kwargs):
        if kind == "job":
            raise RuntimeError("storage unavailable")
        return original(kind, *args, **kwargs)

    monkeypatch.setattr(store, "put", fail)
    from backend.models import Question

    with pytest.raises(RuntimeError):
        jobs.submit(
            Question(requestId="failed-storage", question="Is registration free?"),
            "live_app",
        )
    assert operations.inference.acquire(blocking=False)
    assert operations.inference.acquire(blocking=False)
    operations.inference.release()
    operations.inference.release()


def test_experiment_admission_and_retry(client, monkeypatch):
    pending = []
    monkeypatch.setattr(lab.pool, "submit", lambda fn: pending.append(fn))
    monkeypatch.setattr(lab, "execute_run", lambda *args: None)
    base = {
        "internet": "stable",
        "timeMinutes": 180,
        "moneyPaise": 20000,
        "transport": True,
        "support": True,
        "documents": True,
        "printer": True,
        "language": "English",
    }
    body = {
        "requestId": "experiment-one",
        "question": "Where can I start Udyam registration?",
        "context": base,
        "variant": {**base, "internet": "none"},
        "budget": 3,
    }
    try:
        first = client.post("/runs", json=body)
        assert first.status_code == 202
        assert client.post("/runs", json=body).json() == first.json()
        rejected = client.post("/runs", json={**body, "requestId": "experiment-two"})
        assert rejected.status_code == 429 and rejected.headers["retry-after"] == "2"
    finally:
        if pending:
            pending.pop()()
    accepted = client.post("/runs", json={**body, "requestId": "experiment-three"})
    assert accepted.status_code == 202
    pending.pop()()


def test_legacy_sqlite_migration_preserves_data(monkeypatch, tmp_path):
    import json
    import sqlite3

    path = tmp_path / "legacy.sqlite"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE artifacts (id TEXT PRIMARY KEY,kind TEXT NOT NULL,request TEXT UNIQUE,fingerprint TEXT,payload TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO artifacts VALUES(?,?,?,?,?)",
            (
                "D-old",
                "decision",
                None,
                None,
                json.dumps(
                    {"decisionId": "D-old", "at": "2020", "original": "archived"}
                ),
            ),
        )
    monkeypatch.setattr(config, "DB", path)
    assert store.read("D-old")["original"] == "archived"
    with store.connection() as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.execute("SELECT count(*) FROM artifacts").fetchone()[0] == 1


def test_run_pagination_preserves_direct_lookup(client):
    for i in range(4):
        store.put(
            "run",
            "R-" + str(i),
            {"runId": "R-" + str(i), "at": "2027-01-0" + str(i + 1), "cases": []},
        )
    limited = client.get("/api/metrics?limit=2").json()
    assert len(limited["runs"]) == 2
    assert all(r["runId"] != "R-0" for r in limited["runs"])
    old = client.get("/api/run-metrics/R-0")
    assert (
        old.status_code == 200
        and old.json()["runId"] == "R-0"
        and "stats" in old.json()
    )
