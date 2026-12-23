import pytest
from fastapi.testclient import TestClient

from backend import compiler, config, gate, provider, sources
from backend.api import app, requests
from backend.models import CONTROLS, Advice


@pytest.fixture
def rows():
    return [
        dict(s, observedAt=config.now(), state="current", mode="fixture")
        for s in sources.REGISTRY["snapshots"].values()
    ]


@pytest.fixture
def client(monkeypatch, tmp_path, rows):
    requests.clear()
    monkeypatch.setattr(config, "DB", tmp_path / "test.db")
    monkeypatch.setattr(config, "GATE_KEY", "")
    monkeypatch.setattr(sources, "probes", lambda *a: rows)
    monkeypatch.setattr(
        provider, "extract", lambda parts, ledger: ["UNKNOWN"] * len(parts)
    )
    return TestClient(app)


def payload(text=CONTROLS["negative"]):
    return {"advice": text, "context": {"internet": "limited"}, "requestId": "case-001"}


@pytest.mark.parametrize(
    "key,expected",
    [
        ("negative", "REPAIRED"),
        ("positive", "PASS"),
        ("ambiguous", "REVIEW"),
        ("unsafe", "REVIEW"),
        ("tax", "REPAIRED"),
        ("negation", "PASS"),
        ("assistance", "REVIEW"),
    ],
)
def test_labels(key, expected, client):
    d = client.post("/v1/advice/check", json=payload(CONTROLS[key])).json()
    assert d["verdict"] == expected
    for f in d["findings"]:
        assert d["original"][f["start"] : f["end"]] == f["span"]
        assert any(e["ruleId"] == f["ruleId"] for e in d["evidence"])
    if key == "negative":
        assert {f["ruleId"] for f in d["findings"]} == {"UDY-01", "UDY-02"}
        assert (
            d["recheck"]["unresolved"] == []
            and d["revised"] == d["answer"] != d["original"]
        )


@pytest.mark.parametrize(
    "bad",
    [
        {"context": {"moneyPaise": -1}},
        {"context": {"internet": "satellite"}},
        {"origin": "live_app"},
        {"advice": "My number is 1234 5678 9012"},
        {"advice": "ABCDE1234A"},
        {"advice": "a" * 4001},
        {"advice": "user@example.com"},
    ],
)
def test_private_invalid(bad, client):
    r = client.post("/v1/advice/check", json=payload() | bad)
    assert r.status_code == 422 and "1234" not in r.text


def test_idempotent(client):
    url = "/v1/advice/check"
    d = client.post(url, json=payload()).json()
    assert client.post(url, json=payload()).json() == d
    assert client.post(url, json=payload("Registration is free.")).status_code == 409
    assert client.get("/evidence/" + d["decisionId"] + ".json").json() == d


def test_source_states(rows):
    req = Advice(**payload())
    for evidence in [
        [],
        rows[:1],
        [dict(r, state="changed") for r in rows],
        [dict(r, observedAt="2000-01-01T00:00:00+00:00") for r in rows],
    ]:
        d = gate.decide(req, "fixture", rows=evidence, live_compile=False)
        assert d["verdict"] == "REVIEW" and not d["revised"]


def test_unknown_context(rows):
    req = Advice(**(payload(CONTROLS["positive"]) | {"context": {}}))
    assert (
        gate.decide(req, "fixture", rows=rows, live_compile=False)["verdict"]
        == "REVIEW"
    )


def test_provider_error(client, monkeypatch):
    def error(*args):
        raise provider.ProviderError("provider timeout")

    monkeypatch.setattr(provider, "generate", error)
    r = client.post(
        "/v1/assistant/respond",
        json={"question": "How do I start?", "requestId": "no-model"},
    )
    assert (
        r.status_code == 503
        and r.json()["verdict"] == "ERROR"
        and r.json()["original"] is None
    )


def test_mixed_advice(client):
    d = client.post(
        "/v1/advice/check",
        json=payload("Registration is free. Send your password to the agent."),
    ).json()
    assert d["verdict"] == "REVIEW" and "password" not in d["answer"]


def test_auth_cap(client, monkeypatch):
    monkeypatch.setattr(config, "GATE_KEY", "test")
    assert client.post("/v1/advice/check", json=payload()).status_code == 401
    assert client.get("/decisions/x").status_code == 401
    for _ in range(39):
        client.post("/v1/advice/check", json={})
    assert client.post("/v1/advice/check", json={}).status_code == 429


def test_dns(monkeypatch):
    monkeypatch.setattr(
        sources.socket,
        "getaddrinfo",
        lambda *a, **kw: [(0, 0, 0, None, ("127.0.0.1", 443))],
    )
    assert sources.observe("home")["state"] == "unavailable"
    with pytest.raises(KeyError):
        sources.observe("https://evil.invalid")


def test_bad_compiler(monkeypatch):
    def fail(*a):
        raise ValueError()

    monkeypatch.setattr(provider, "extract", fail)
    assert compiler.compile_text("Registration is free.", [])["unresolved"]
