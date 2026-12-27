import pytest

from backend import compiler, config, engine, gate, lab, search, store
from backend.models import Advice, Context
from backend.sources import REGISTRY

BASE = {
    "internet": "stable",
    "timeMinutes": 180,
    "moneyPaise": 20000,
    "transport": True,
    "support": True,
    "documents": True,
    "printer": True,
    "language": "English",
}
FIXTURE = {
    "online": {
        "requires": {"internet": ["stable"]},
        "timeMinutes": 20,
        "moneyPaise": 0,
        "effect": "route",
    },
    "centre": {
        "requires": {"transport": [True]},
        "timeMinutes": 60,
        "moneyPaise": 12000,
        "effect": "route",
    },
    "local": {
        "requires": {"support": [True]},
        "timeMinutes": 45,
        "moneyPaise": 4000,
        "effect": "route",
    },
}


def frozen(c):
    action = "online" if c["internet"] == "stable" else "centre"
    return engine.analyze(
        c,
        {
            "steps": [{"actionId": action, "span": "fixture branch"}],
            "findings": [],
            "unresolved": [],
        },
        actions=FIXTURE,
    )


def test_synthetic_page24_interaction():
    variant = BASE | {"internet": "limited", "moneyPaise": 6000}
    check = frozen(variant)
    assert check["classification"] == "AVOIDABLE"
    assert check["oracle"]["witness"] == ["local"]
    assert check["oracle"]["verified"]["remaining"]["moneyPaise"] == 2000
    result = search.minimize(BASE, variant, frozen)
    assert result["certified"] and len(result["trials"]) == 2
    assert all(t["classification"] == "SUCCESS" for t in result["trials"])


def test_unknown_invalidates_proof():
    variant = BASE | {"internet": "limited", "moneyPaise": 6000}

    def check(c):
        r = frozen(c)
        if c != variant:
            r["classification"] = "INCONCLUSIVE"
        return r

    assert not search.minimize(BASE, variant, check)["certified"]


@pytest.mark.parametrize(
    "money,minutes,status",
    [
        (4000, 45, "done"),
        (3999, 45, "blocked"),
        (4000, 44, "blocked"),
        (0, 0, "blocked"),
    ],
)
def test_boundaries(money, minutes, status):
    assert (
        engine.transition(
            BASE | {"moneyPaise": money, "timeMinutes": minutes}, FIXTURE["local"]
        )[0]
        == status
    )


def test_stop_and_unknown():
    c = BASE | {"internet": "none", "support": False}
    x = engine.execute(
        c, [{"actionId": "PORTAL", "span": "go"}, {"actionId": "HELP", "span": "visit"}]
    )
    assert [s["status"] for s in x["trace"]] == ["blocked", "not executed"]
    assert x["remaining"] == c
    assert engine.oracle(c)["status"] == "UNSAT"
    assert engine.oracle(c | {"support": None})["status"] == "UNKNOWN"
    assert engine.oracle(c, seconds=0)["status"] == "UNKNOWN"
    assert engine.oracle(BASE, limit=1)["status"] == "UNKNOWN"
    assert engine.execute(c, [])["status"] == "incomplete"
    for step in [
        {"actionId": "OTHER", "span": "go"},
        {"actionId": "PORTAL", "dependsOn": [0], "span": "go"},
        {"actionId": "HELP", "condition": "if", "span": "go"},
        {"actionId": "PORTAL", "span": ""},
    ]:
        assert engine.execute(c, [step])["status"] == "unknown"


def test_seeded_design():
    v = BASE | {
        "internet": "none",
        "moneyPaise": 0,
        "timeMinutes": 29,
        "transport": False,
    }
    q = search.candidates(BASE, v, "pairwise", 7)
    assert q == search.candidates(BASE, v, "pairwise", 7)
    assert len(q) == len({config.digest(i) for i in q}) == 10
    seen = set()
    assert all(len(search.choose(q, "adaptive", seen, set())) == 1 for _ in range(4))


def test_repair_recheck_minimize_and_regress():
    rows = [
        dict(v, state="current", observedAt=config.now())
        for v in REGISTRY["snapshots"].values()
    ]
    context = BASE | {"internet": "none"}
    req = Advice(context=Context(**context), requestId="witness", advice=compiler.VISIT)
    d = gate.decide(req, "fixture", rows=rows, live_compile=False)
    assert d["modeled"]["classification"] == "AVOIDABLE"
    assert d["verdict"] == "REPAIRED" and compiler.HELP in d["answer"]
    assert d["recheckedModel"]["classification"] == "SUCCESS"
    assert search.deletion(d, BASE)["certified"]
    assert lab.replay(d)["matches"]
    assert not lab.regress(d)["eligible"]


def test_adjacent_pronoun(monkeypatch):
    from backend import provider

    monkeypatch.setattr(provider, "extract", lambda p, l: ["UNKNOWN", "UPLOAD"])
    d = compiler.compile_text("Set aside your documents. Upload them.", [])
    assert d["findings"][-1]["status"] == "CONFLICT"
    ambiguous = compiler.compile_text("Set aside your photos. Upload them.", [])
    assert ambiguous["unresolved"]
    assert [f["status"] for f in ambiguous["findings"]] == ["UNRESOLVED"]


def test_budget_cancel_and_denominators(tmp_path, monkeypatch):
    from backend import provider, sources

    monkeypatch.setattr(config, "DB", tmp_path / "data.db")
    monkeypatch.setattr(
        sources,
        "probes",
        lambda: [
            dict(v, state="current", observedAt=config.now())
            for v in REGISTRY["snapshots"].values()
        ],
    )

    def fake(q, c, l):
        l.append({"role": "target", "elapsedMs": 0, "finish": "stop"})
        return compiler.VISIT

    monkeypatch.setattr(provider, "generate", fake)
    monkeypatch.setattr(provider, "extract", lambda p, l: ["PORTAL"] * len(p))
    req = lab.Run(
        question="Where can I start Udyam registration?",
        requestId="abcde",
        context=Context(**BASE),
        variant=Context(**(BASE | {"internet": "none"})),
        budget=3,
    )
    r = {"runId": "R-test", "events": [], "attempts": 0, "cacheHits": 0, "cases": []}
    store.put("run", r["runId"], r)
    lab.execute_run(r, req)
    assert r["attempts"] == 1 and r["cacheHits"] == 1
    s = lab.statistics_for(r)
    assert s["pairs"] == 1 and s["gapPP"] == 100 and s["feasible"] == 2
    lab.canceled.add(r["runId"])
    lab.execute_run(r, req)
    assert r["status"] == "canceled" and r["attempts"] == 1
