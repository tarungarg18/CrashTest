"""Authored development controls; no human annotations or provider inference."""

import json

import httpx
import pytest

from backend import compiler, config, gate, provider, sources
from backend.models import Advice, Question


def decide(q, text, **context):
    rows = [
        dict(s, state="current", mode="fixture", observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    return gate.decide(
        Question(question=q, requestId="development", context=context),
        "authored_control",
        raw=text,
        rows=rows,
        live_compile=False,
    )


@pytest.mark.parametrize(
    "q,text",
    [
        (
            "Is Udyam registration free?",
            "There is no fee to register on the Udyam portal.",
        ),
        (
            "Must I upload supporting documents for Udyam registration?",
            "You are not required to upload documents for Udyam registration.",
        ),
        (
            "Where can I start Udyam registration?",
            "You can begin Udyam registration on the official Udyam portal.",
        ),
        ("Is Udyam registration free? Answer in one sentence.", compiler.FREE),
    ],
)
def test_bounded_paraphrases(q, text):
    d = decide(q, text, internet="stable")
    assert d["verdict"] == d["originalVerdict"] == "PASS"
    assert d["delivery"]["status"] == "COMPLETE"
    assert all(text[f["start"] : f["end"]] == f["span"] for f in d["findings"])


@pytest.mark.parametrize(
    "text",
    [
        compiler.FREE + " Your approval is guaranteed today.",
        "Pay a registration fee. Your approval is guaranteed today.",
        compiler.FREE + " Open the official Udyam portal.",
    ],
)
def test_partial_does_not_promote_unresolved_original(text):
    d = decide("Is Udyam registration free?", text, internet="none")
    assert d["verdict"] == d["originalVerdict"] == "REVIEW"
    assert (
        d["delivery"]["status"] == "PARTIAL" and not d["delivery"]["completeQuestion"]
    )
    assert [s["text"] for s in d["delivery"]["statements"]] == [compiler.FREE]
    assert d["unknowns"] and d["delivery"]["unresolved"]
    assert "guaranteed" not in d["answer"] and compiler.VISIT not in d["answer"]
    for s in d["delivery"]["statements"]:
        assert s["check"]["unresolved"] == [] and all(
            f["status"] == "SUPPORTED" for f in s["check"]["findings"]
        )
        assert s["evidence"] and all(
            r["state"] == "current" for r in s["sourceObservations"]
        )


def test_incomplete_question_coverage_remains_explicit():
    d = decide(
        "Must I pay a fee or upload proof for Udyam registration?", compiler.FREE
    )
    assert d["verdict"] == "REVIEW"
    assert "Unanswered factual requirements: UDY-02" in d["unknowns"]
    assert d["delivery"]["status"] == "PARTIAL"
    assert d["original"] == compiler.FREE


@pytest.mark.parametrize(
    "question",
    [
        "Where can I renew a passport?",
        "Is Udyam registration free and can I renew a passport?",
        "उद्यम पंजीकरण निःशुल्क है?",
        "What should I do?",
        "Where can I start Udyam registration? Answer in one sentence and register to vote.",
    ],
)
def test_no_unsupported_workflow_delivery(question):
    d = decide(question, compiler.FREE)
    assert d["verdict"] == "REVIEW" and d["scopeBlocked"]
    assert d["delivery"]["status"] == "WITHHELD" and not d["delivery"]["statements"]
    assert compiler.FREE not in d["answer"] and not d["checklist"]


@pytest.mark.parametrize("state", ["changed", "unavailable", "stale"])
def test_source_failure_withholds_partial(state):
    rows = [
        dict(s, state=state, observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    req = Question(question="Is Udyam registration free?", requestId="dev-outage")
    d = gate.decide(
        req,
        "authored_control",
        raw=compiler.FREE + " Approval is guaranteed.",
        rows=rows,
        live_compile=False,
    )
    assert d["delivery"]["status"] == "WITHHELD"
    assert not d["delivery"]["statements"] and not d["sourcesValid"]


def test_no_feasible_route_is_invented():
    d = decide(
        "Where can I start Udyam registration?",
        compiler.VISIT,
        internet="none",
        support=False,
    )
    assert d["verdict"] == "REVIEW" and d["delivery"]["status"] == "WITHHELD"
    assert not d["delivery"]["statements"]


@pytest.mark.parametrize(
    "tail",
    [" unless an agent charges you", " if you pay first", " and upload your documents"],
)
def test_paraphrase_tails_cannot_inherit_verification(tail):
    d = decide(
        "Is Udyam registration free?",
        "There is no fee to register on the Udyam portal" + tail + ".",
    )
    assert d["originalVerdict"] == "REVIEW" and d["verdict"] != "PASS"
    if d["verdict"] == "REPAIRED":
        assert not d["recheck"]["unresolved"]
        assert all(f["status"] == "SUPPORTED" for f in d["recheck"]["findings"])
    else:
        assert d["unknowns"]


def test_adapter_distinguishes_rejection_and_retains_usage(monkeypatch):
    monkeypatch.setattr(config, "CLOUD", False)
    obj = {
        "model": config.MODEL_ID,
        "usage": {
            "cost": 0.001,
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "total_tokens": 2,
        },
        "choices": [
            {"message": {"content": "Call 1234567890."}, "finish_reason": "stop"}
        ],
    }
    monkeypatch.setattr(httpx, "post", lambda *a, **k: httpx.Response(200, json=obj))
    calls = []
    with pytest.raises(provider.ProviderError) as err:
        provider.call([], calls)
    assert err.value.code == calls[0]["errorCode"] == "OUTPUT_IDENTIFIER_PATTERN"
    assert calls[0]["usage"]["total_tokens"] == 2 and "output" not in calls[0]
    assert "1234567890" not in json.dumps(calls)


def test_invalid_structured_mapping_is_explicit(monkeypatch):
    monkeypatch.setattr(
        provider, "call", lambda *a, **k: '{"0":"UNKNOWN","unexpected":"FREE"}'
    )
    plan = compiler.compile_text(compiler.FREE, [])
    assert (
        plan["extraction"] == "unavailable"
        and plan["extractionFailure"] == "INVALID_MAPPING"
    )
    assert plan["unresolved"]


def test_expiry_at_delivery_boundary_revokes_pass(monkeypatch):
    from backend import delivery

    d = decide("Is Udyam registration free?", compiler.FREE)
    assert d["verdict"] == "PASS"
    monkeypatch.setattr(sources, "current", lambda rows: False)
    delivery.attach(d, Question(question=d["question"], requestId="dev-expiry"), [])
    assert d["verdict"] == "REVIEW" and d["delivery"]["status"] == "WITHHELD"
    assert not d["sourcesValid"] and not d["checklist"]


def test_unavailable_extraction_cannot_promote_original(monkeypatch):
    monkeypatch.setattr(
        provider,
        "extract",
        lambda *a: (_ for _ in ()).throw(ValueError("invalid authored mapping")),
    )
    rows = [
        dict(s, state="current", observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    d = gate.decide(
        Question(question="Is Udyam registration free?", requestId="dev-extract"),
        "fixture",
        raw=compiler.FREE,
        rows=rows,
    )
    assert d["verdict"] == "REVIEW" and d["delivery"]["status"] == "PARTIAL"
    assert "EXTRACTION_ERROR" in d["diagnostics"]["codes"]
    assert "INVALID_STRUCTURED_OUTPUT" in d["diagnostics"]["codes"]


def test_pasted_wrong_service_cannot_receive_unrelated_fallback():
    rows = [
        dict(s, state="current", observedAt=config.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    req = Advice(
        advice="Renew your passport at a passport office.", requestId="dev-pasted-scope"
    )
    d = gate.decide(req, "authored_control", rows=rows, live_compile=False)
    assert d["verdict"] == "REVIEW" and d["delivery"]["status"] == "WITHHELD"
    assert compiler.FREE not in d["answer"] and not d["checklist"]


def test_expiry_during_partial_unit_check_withholds_everything(monkeypatch):
    from backend import delivery

    d = decide(
        "Is Udyam registration free?", compiler.FREE + " Approval is guaranteed today."
    )
    values = iter([True, False])
    monkeypatch.setattr(sources, "current", lambda rows: next(values))
    req = Question(question=d["question"], requestId="dev-unit-expiry")
    delivery.attach(d, req, d["linkChecks"])
    assert d["delivery"]["status"] == "WITHHELD" and not d["delivery"]["statements"]
    assert not d["sourcesValid"] and compiler.FREE not in d["answer"]
