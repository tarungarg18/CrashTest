"""Source-review findings reproduced with authored inputs and observations."""

import pytest

from backend import compiler, config, gate, provider, sources
from backend.models import Question


def run(question, text=compiler.VISIT, rows=None, **context):
    rows = (
        rows
        if rows is not None
        else [
            dict(s, state="current", mode="fixture", observedAt=config.now())
            for s in sources.REGISTRY["snapshots"].values()
        ]
    )
    req = Question(question=question, context=context, requestId="review-regression")
    return gate.decide(req, "authored_control", raw=text, rows=rows, live_compile=False)


@pytest.mark.parametrize(
    "q,selected,effective,conflict",
    [
        ("I am offline. Where can I start Udyam registration?", "stable", "none", True),
        (
            "I have limited internet. Where can I start Udyam registration?",
            "stable",
            "limited",
            True,
        ),
        (
            "I am offline. I have stable internet. Where can I start Udyam registration?",
            "stable",
            "none",
            True,
        ),
        (
            "I might be offline. Where can I start Udyam registration?",
            "stable",
            "unknown",
            True,
        ),
        (
            "I am offline. Where can I start Udyam registration?",
            "unknown",
            "none",
            False,
        ),
        (
            "I have limited internet. Where can I start Udyam registration?",
            "limited",
            "limited",
            False,
        ),
    ],
)
def test_reconciliation_preserves_input_and_trace(q, selected, effective, conflict):
    d = run(q, internet=selected)
    assert (
        d["question"] == q
        and d["declaredContext"]["internet"] == selected
        and d["context"]["internet"] == effective
    )
    r = d["constraintReconciliation"]
    assert bool(r["conflicts"]) is conflict
    assert all(q[s["start"] : s["end"]] == s["span"] for s in r["statements"])
    assert d["modeled"]["execution"]["trace"][0]["before"]["internet"] == effective
    if conflict or effective in ("none", "unknown"):
        assert (
            d["verdict"] == "REVIEW"
            and d["actionPolicy"]["portal"]["kind"] != "RECOMMENDED"
        )
        assert not d["revised"] and not d["delivery"]["statements"]
    else:
        assert (
            d["verdict"] == "PASS"
            and d["actionPolicy"]["portal"]["kind"] == "RECOMMENDED"
        )


def test_missing_profile_and_consistent_offline():
    q = "I am offline. Where can I start Udyam registration?"
    for context in ({}, {"internet": "none"}):
        d = run(q, **context)
        assert (
            d["context"]["internet"] == "none"
            and not d["constraintReconciliation"]["conflicts"]
        )
        assert d["verdict"] == "REVIEW"


def test_conflict_does_not_prevent_independent_factual_answer():
    d = run(
        "I am offline. Is Udyam registration free?",
        compiler.FREE,
        internet="stable",
        timeMinutes=0,
    )
    assert d["verdict"] == "PASS" and d["modeled"]["classification"] == "NOT_APPLICABLE"
    assert d["constraintReconciliation"]["requiresClarification"]
    assert d["actionPolicy"]["portal"]["kind"] == "CONDITIONAL_REFERENCE"
    assert d["actionPolicy"]["saveGuidance"] and d["actionPolicy"]["offline"]
    assert "Conditional official reference" in d["exportText"]


def test_generation_and_repair_share_reconciled_context(monkeypatch):
    seen = []

    def generate(q, context, ledger):
        seen.append(context.copy())
        return compiler.VISIT

    monkeypatch.setattr(provider, "generate", generate)
    monkeypatch.setattr(
        provider, "extract", lambda spans, ledger: ["UNKNOWN"] * len(spans)
    )
    rows = [
        dict(s, state="current", observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    req = Question(
        question="I am offline. Where can I start Udyam registration?",
        context={"internet": "stable"},
        requestId="generation-context",
    )
    d = gate.decide(req, "fixture", rows=rows, visible={"internet": "stable"})
    assert (
        seen[0]["internet"] == d["context"]["internet"] == "none"
        and req.context.internet == "stable"
    )
    assert d["verdict"] == "REVIEW" and not d["revised"]


@pytest.mark.parametrize("state", ["changed", "unavailable", "stale"])
def test_withheld_fallback_is_not_actionable(state):
    rows = [
        dict(s, state=state, observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    d = run("Where can I start Udyam registration?", rows=rows, internet="stable")
    assert d["delivery"]["status"] == "WITHHELD" and not d["checklist"]
    assert (
        not d["actionPolicy"]["saveGuidance"]
        and not d["actionPolicy"]["portal"]["actionAvailable"]
    )
    assert compiler.VISIT not in d["answer"] and "Review summary" in d["exportText"]


def test_factual_question_does_not_recommend_portal():
    d = run("Is Udyam registration free?", compiler.FREE, internet="stable")
    assert d["actionPolicy"]["portal"]["kind"] == "CONDITIONAL_REFERENCE"
    assert d["checklist"] == [compiler.FREE]
    assert "Verified recommended action" not in d["exportText"]


def test_wrong_service_has_no_portal_reference():
    d = run("Where can I renew a passport?", internet="stable")
    assert d["actionPolicy"]["portal"]["kind"] == "HIDDEN"
    assert config.PORTAL not in d["exportText"] and not d["checklist"]


def test_unmodeled_device_is_preserved():
    d = run(
        "I only have a mobile phone. Where can I start Udyam registration?",
        internet="stable",
    )
    assert d["verdict"] == "REVIEW" and d["constraintReconciliation"]["unmodeled"]
    assert not d["actionPolicy"]["portal"]["actionAvailable"]
