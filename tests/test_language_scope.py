import pytest

from backend import config, gate, sources
from backend.language_scope import PROPOSALS, inspect_clauses
from backend.models import Advice


@pytest.mark.parametrize("language,column", [("Hindi", 4), ("Hinglish", 5)])
def test_proposals_keep_exact_spans_and_never_authorize(language, column):
    rows = [
        dict(s, observedAt=config.now(), state="current", mode="fixture")
        for s in sources.REGISTRY["snapshots"].values()
    ]
    for proposal in PROPOSALS:
        raw = "  " + proposal[column] + "।  Pay the agent."
        request = Advice(
            requestId="native-scope-test",
            advice=raw,
            context={"language": language, "internet": "none"},
        )
        decision = gate.decide(
            request, "authored_control", rows=rows, live_compile=False
        )
        assert decision["verdict"] == "REVIEW"
        analysis = decision["languageAnalysis"]
        (candidate,) = analysis["candidates"]
        assert candidate["ruleId"] == "UDY-" + proposal[0]
        assert candidate["proposedRelation"] == proposal[2]
        assert candidate["actionId"] == (proposal[3] or None)
        assert (
            decision["original"][candidate["start"] : candidate["end"]]
            == candidate["span"]
        )
        assert analysis["unrecognized"][0]["span"] == "Pay the agent."
        if candidate["actionId"] == "PORTAL":
            assert (
                candidate["requiresConnectivity"]
                and candidate["reportedInternet"] == "none"
            )


@pytest.mark.parametrize(
    "raw",
    [
        "Udyam registration free hai?",
        "Agar Udyam registration free hai",
        "Documents upload karna zaroori nahi nahi hai",
        "Udyam registration free hai lekin agent ko pay karein",
    ],
)
def test_unsupported_scope(raw):
    result = inspect_clauses(raw, "Hinglish", "unknown")
    assert not result["candidates"] and result["unrecognized"]
