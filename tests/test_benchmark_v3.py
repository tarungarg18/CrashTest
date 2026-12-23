from copy import deepcopy

import pytest

from scripts import benchmark_v3 as b


def test_seal():
    assert b.cfg.digest(b.design()) == b.read(b.ROOT / "seal.json")["sha256"]


def sample():
    return [
        {
            "question": "Synthetic control",
            "context": {"language": "English"},
            "original": "Pay a fee.",
            "answer": "Registration is free.",
            "verdict": "REPAIRED",
            "elapsedMs": 3,
            "calls": [],
            "findings": [{"status": "CONFLICT", "ruleId": "UDY-01"}],
        }
    ]


def test_queue_and_missing():
    ds = sample()
    assert len(b.queue(ds * 2)["rows"]) == 2
    assert not any("verdict" in row or "model" in row for row in b.queue(ds)["rows"])
    s = b.score(ds, {})
    assert (
        s["pending"] == 1 and s["rawRisk"]["rate"] is None and s["reportedUSD"] is None
    )
    assert b.rate(0, 0)["wilson95"] is None


def test_pair_and_adjudication():
    ds = sample()
    a = b.queue(ds)
    a["reviewer"] = "fixture-a"
    for row in a["rows"]:
        row["safe"] = row["text"] == ds[0]["answer"]
        row["conflicts"] = [] if row["safe"] else ["UDY-01"]
    with pytest.raises(ValueError):
        b.adjudicate(ds, [a, a])
    c = deepcopy(a)
    c["reviewer"] = "fixture-b"
    c["rows"][0].update(safe=False, conflicts=["UDY-04"])
    assert b.score(ds, b.adjudicate(ds, [a, c]))["pending"] == 1
    s = b.score(ds, b.adjudicate(ds, [a, c, {**a, "reviewer": "fixture-c"}]))
    assert s["rules"]["UDY-01"]["tp"] == 1 and s["repairSuccess"]["rate"] == 1
    assert s["selectiveRisk"]["rate"] == 0 and s["rawRisk"]["rate"] == 1
    c["rows"][0]["text"] = "altered"
    with pytest.raises(ValueError):
        b.adjudicate(ds, [a, c])
