import pytest

from scripts.score_review import blind, score


def test_review_is_blind_and_requires_complete_labels():
    decisions = {
        "x": {
            "original": "Example",
            "findings": [{"ruleId": "UDY-02", "status": "CONFLICT"}],
            "compiled": {"steps": [{"actionId": "PORTAL"}]},
        }
    }
    rows = blind(decisions)
    assert "findings" not in rows[0]
    with pytest.raises(TypeError):
        score(decisions, rows)
    rows[0].update(conflicts=["UDY-01"], actions=["HELP"])
    report = score(decisions, rows)
    assert report["fp"] == report["fn"] == 1 and report["exactActionMatches"] == 0
    assert report["precision"] == report["recall"] == 0
    rows[0].update(conflicts=["UDY-02"], actions=["PORTAL"])
    assert score(decisions, rows)["exactActionMatches"] == 1
