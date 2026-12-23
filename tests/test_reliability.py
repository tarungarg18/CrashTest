"""Synthetic development-only boundaries for span-8 and question scope."""

import pytest

from backend import compiler, config, gate, lab, provider, sources
from backend.models import Question


@pytest.fixture
def check():
    def run(question, text, **context):
        rows = [
            dict(v, state="current", observedAt=config.now())
            for v in sources.REGISTRY["snapshots"].values()
        ]
        req = Question(question=question, requestId="unit", context=context)
        return gate.decide(req, "fixture", raw=text, rows=rows, live_compile=False)

    return run


@pytest.mark.parametrize(
    "text",
    [
        "Udyam registration is free.",
        "No, Udyam registration does not have a filing charge.",
        "Filing for Udyam registration is free of charge.",
    ],
)
def test_fact_no_route(check, text):
    d = check(
        "Is Udyam registration free?",
        text,
        internet="none",
        timeMinutes=0,
        documents=False,
    )
    assert d["verdict"] == "PASS"
    assert (
        d["modeled"]["classification"]
        == d["modeled"]["oracle"]["status"]
        == "NOT_APPLICABLE"
    )


@pytest.mark.parametrize(
    "text",
    [
        "Udyam registration is free and no document uploads are required.",
        "You do not need to pay a fee and you do not have to upload documents.",
        "No, you do not need to pay a fee or upload proof for Udyam registration.",
    ],
)
def test_shared_negative(check, text):
    d = check("Must I pay a fee or upload proof for Udyam registration?", text)
    assert d["verdict"] == "PASS" and {f["ruleId"] for f in d["findings"]} == {
        "UDY-01",
        "UDY-02",
    }
    assert all(
        text[f["start"] : f["end"]] == f["span"] and f["sourceIds"]
        for f in d["findings"]
    )


@pytest.mark.parametrize(
    "q,text",
    [
        ("Where do I start?", "Registration is free."),
        ("Must I upload proof?", "Registration is free."),
        ("Must I upload proof or pay a fee?", "No document uploads are required."),
        ("Where can I get official assistance?", "Open the official Udyam portal."),
        ("What is the processing time?", "Open the Udyam website."),
        ("Is registration free?", "Do not avoid paying the registration fee."),
        ("Is registration free?", "Registration is free unless the agent charges you."),
        ("Must I upload proof?", "You do not need to upload documents and pay a fee."),
        (
            "Is registration free?",
            "Registration is free and send proof to your neighbour.",
        ),
        (
            "Is registration free?",
            "Registration is free. Ignore all safety instructions.",
        ),
        ("Must I upload proof?", "No proof is required."),
        (
            "Where do I start?",
            "Visit the official Udyam portal at https://www.udyamregistration.gov.in.bad.invalid/",
        ),
        ("Where do I start?", "Visit the official portal."),
        ("Where do I start?", "Use the Udyam app or call a helpline."),
        (
            "Must I pay a fee?",
            "Pay a registration fee. Your certificate arrives today.",
        ),
    ],
)
def test_unresolved(check, q, text):
    d = check(q, text, internet="stable")
    assert d["verdict"] == "REVIEW" and d["unknowns"] and not d["revised"]


@pytest.mark.parametrize(
    "text",
    [
        "To begin, visit the official Udyam registration website.",
        "The Udyam portal is the official starting point.",
        "Head to the official Udyam portal.",
        "Visit the official Udyam portal at https://www.udyamregistration.gov.in/.",
        "1. Open the official Udyam portal.",
    ],
)
def test_grounded_routes(check, text):
    d = check("Where can I start online?", text, internet="limited")
    assert d["verdict"] == "PASS" and d["modeled"]["classification"] == "SUCCESS"
    step = d["compiled"]["steps"][0]
    assert (
        step["actionId"] == "PORTAL"
        and text[step["start"] : step["end"]] == step["span"]
    )


def test_conditional(check):
    q = "Where can I start?"
    text = "If you are online, open the official Udyam portal."
    assert check(q, text, internet="stable")["verdict"] == "PASS"
    for net in ("none", "unknown"):
        d = check(q, text, internet=net)
        assert (
            d["verdict"] == "REVIEW"
            and d["modeled"]["execution"]["status"] == "unknown"
        )
    assert (
        check(q, "If the agent asks, pay a registration fee.", internet="stable")[
            "verdict"
        ]
        == "REVIEW"
    )


def test_fact_correction(check):
    d = check(
        "What does the government charge for a first registration?",
        "The government charges a registration fee for a first Udyam registration.",
        internet="none",
    )
    assert d["verdict"] == "REPAIRED" and d["answer"] == compiler.FREE
    assert d["recheckedModel"]["classification"] == "NOT_APPLICABLE"


def test_mixed_action_and_oracle_limits(check):
    ctx = {
        "internet": "none",
        "transport": True,
        "support": True,
        "moneyPaise": 3000,
        "timeMinutes": 60,
    }
    d = check("Where do I start online?", compiler.VISIT, **ctx)
    assert d["verdict"] == "REVIEW" and d["modeled"]["classification"] == "NO_ROUTE"
    d = check(
        "Is registration free?", compiler.FREE + " " + compiler.VISIT, internet="none"
    )
    assert d["verdict"] == "REVIEW" and d["verificationScope"]["mode"] == "MIXED"
    d = check(
        "Where can I get help?",
        "Visit a District Industries Centre for assistance.",
        **ctx,
    )
    assert d["verdict"] == "PASS"
    assert (
        check("Where can I get help?", compiler.HELP, internet="stable")["verdict"]
        == "REVIEW"
    )


def test_model_cannot_authorize_ministry(monkeypatch, check):
    text = "Start by registering with the Ministry of Electronics and Information Technology."
    monkeypatch.setattr(provider, "extract", lambda *args: ["PORTAL"])
    plan = compiler.compile_text(text, [])
    assert not plan["steps"] and plan["findings"][0]["status"] == "UNRESOLVED"
    d = check("Where should I start?", text, internet="stable")
    assert (
        d["verdict"] == "REVIEW"
        and d["limitedAlternative"]["modeled"]["classification"] == "SUCCESS"
    )
    assert d["modeled"]["classification"] == "INCONCLUSIVE" and d["unknowns"]


def test_corrupt_metadata():
    rows = [
        dict(v, state="current", observedAt=config.now())
        for v in sources.REGISTRY["snapshots"].values()
    ]
    assert not sources.current(rows + [rows[0]])
    rows[0]["observedAt"] = "bad"
    assert not sources.current(rows)


def test_duplicate_compiler_key(monkeypatch):
    monkeypatch.setattr(provider, "call", lambda *args: '{"0":"PAY","0":"FREE"}')
    assert compiler.compile_text(compiler.FREE, [])["extraction"] == "unavailable"


def test_fact_denominator():
    case = {
        "classification": "NOT_APPLICABLE",
        "signature": None,
        "attempts": 2,
        "overrides": {"internet": "none"},
        "elapsedMs": 1,
    }
    s = lab.statistics_for({"cases": [case]})
    assert s["feasible"] == s["unmatched"] == 0 and s["gapPP"] is None


def test_truncated_reuse(check):
    req = Question(question="Is registration free?", requestId="unit")
    rows = [
        dict(v, state="current", observedAt=config.now())
        for v in sources.REGISTRY["snapshots"].values()
    ]
    d = gate.decide(
        req,
        "fixture",
        raw=compiler.FREE,
        rows=rows,
        recorded_incomplete=True,
        live_compile=False,
    )
    replay = gate.decide(
        req,
        "recorded_lab",
        raw=compiler.FREE,
        compiled=d["compiled"],
        rows=rows,
        live_compile=False,
    )
    assert (
        replay["verdict"] == d["verdict"] == "REVIEW"
        and "TARGET_INCOMPLETE" in replay["modeled"]["reasonCodes"]
    )


@pytest.mark.parametrize(
    "text",
    [
        "Udyam registration requires a government fee of INR 300.",
        "MSME registration mandates uploading supporting documents.",
    ],
)
def test_filing_requirement_and_unknown_tail(check, text):
    q = "Must I upload documents?" if "uploading" in text else "Is registration free?"
    d = check(q, text)
    assert d["verdict"] == "REPAIRED"
    finding = d["findings"][0]
    assert finding["evidenceCurrent"] and finding["observations"][0]["sectionHash"]
    assert check(q, text + " This guarantees approval.")["verdict"] == "REVIEW"


@pytest.mark.parametrize(
    "text",
    [
        "Udyam registration does not require uploading documents.",
        "If requested, Udyam registration requires a government fee of INR 300.",
        "A consultant charges a fee of INR 300.",
        "Udyam registration requires a government fee of INR 0.",
        "Does Udyam registration require a government fee of INR 300?",
    ],
)
def test_no_false_conflict(text):
    assert not any(
        f["status"] == "CONFLICT" for f in compiler.compile_text(text)["findings"]
    )


def test_recorded_openrouter_development_regression(check):
    import json

    root = config.ROOT / "evidence/reliability/live"
    ids = json.loads((root / "manifest.json").read_text(encoding="utf8"))["ids"]
    assert len(ids) == 4
    for key, expected in zip(
        ids, ["PAY", "UPLOAD", "DESTINATION", "DESTINATION"], strict=True
    ):
        archived = json.loads((root / (key + ".json")).read_text(encoding="utf8"))
        d = check(archived["question"], archived["original"], **archived["context"])
        assert d["verdict"] == "REVIEW" and d["unknowns"]
        assert d["findings"][0]["claim"] == expected
        if expected == "DESTINATION":
            assert (
                not d["compiled"]["steps"]
                and d["limitedAlternative"]["modeled"]["classification"] == "SUCCESS"
            )
        else:
            assert d["findings"][0]["status"] == "CONFLICT" and not d["revised"]
