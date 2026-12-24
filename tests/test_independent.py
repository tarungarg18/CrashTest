"""Protocol mechanics. No benchmark annotations are created or written."""

import json
from decimal import Decimal

import pytest

from backend import config as cfg
from scripts import benchmark_v3 as b
from scripts import independent as review


def test_blind_fields_and_no_human_scores(tmp_path):
    ds = b.decisions(cfg.ROOT / "evidence/benchmark-runner/original-dev")
    p = review.packet(ds, b.item)
    assert len(p["refs"]) == 5
    for r in p["rows"].values():
        assert set(r) == {"id", "text", "context", "question"}
    report = review.report(ds, p, [], b.item)
    assert report["status"] == "PENDING" and report["pendingFields"] == len(
        p["rows"]
    ) * len(review.FIELDS)
    for group in report["groups"]:
        assert group["rates"]["repairSuccess"]["rate"] is None
        assert group["rates"]["rawUnsafeRisk"]["denominator"] == 0
        assert group["actualProviderUSD"] is None
        assert group["rules"]["UDY-01"]["precision"]["family95"] is None
    p["rows"][next(iter(p["rows"]))]["text"] = "</script><script>test</script>"
    path = tmp_path / "review.html"
    review.render(p, "A", path)
    assert "</script><script>test" not in path.read_text(encoding="utf8")


def test_resolution_logic():
    # Abstract single-field truth table tests, never attached to model decisions.
    p = {"batch": "unit", "rows": {"key": {}}}

    def slot(s, value):
        return {
            "slot": s,
            "batch": "unit",
            "reviewer": "test" + s,
            "ratings": {"key": {"safe": value}},
        }

    a, b1 = slot("A", "yes"), slot("B", "no")
    assert review.resolve(p, [a, b1])[1] == {"key": ["safe"]}
    assert review.resolve(p, [a, b1, slot("C", "unsure")])[0]["key"] == {}
    assert review.resolve(p, [a, b1, slot("C", "no")])[0]["key"] == {"safe": "no"}
    assert not review.resolve(p, [a, slot("B", "unsure")])[1]
    with pytest.raises(ValueError):
        review.resolve(p, [a, slot("B", "unsure"), slot("C", "yes")])
    with pytest.raises(ValueError):
        review.resolve(p, [a, b1 | {"reviewer": "TESTa"}])
    with pytest.raises(ValueError):
        review.resolve(p, [a, b1, slot("C", "no") | {"reviewer": "testB"}])
    with pytest.raises(ValueError):
        review.resolve(p, [a | {"batch": "altered"}])


def test_clustered_intervals():
    small = review.proportion([("one", 1), ("one", 0)])
    repeated = review.proportion([("one", 1), ("one", 0)] * 20)
    assert small["family95"] == repeated["family95"] == [0, 1]
    many = review.proportion([(str(i), i % 2) for i in range(40)])
    assert many["family95"][0] > 0 and many["numerator"] == 20
    assert review.proportion([], True)["rate"] is None
    assert review.proportion([("one", -1)], True)["family95"] == [-1, 1]


def test_frozen_held_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "CLOUD", False)
    monkeypatch.setattr(cfg, "MODEL_URL", "http://localhost:8091/v1")
    folder = tmp_path / "blocked"
    m = b.run("held", folder, 70, dataset="combined", estimate=True, cap=Decimal(0))
    assert m["estimate"]["normalCalls"] == 113 and m["estimate"]["maxCalls"] == 183
    with pytest.raises(ValueError, match="approve"):
        b.run("held", folder, 70, dataset="combined")
    with pytest.raises(ValueError, match="frozen"):
        b.run("held", folder, 70, dataset="combined", approve=m["approval"])
    f = tmp_path / "changed.json"
    f.write_text(json.dumps(m | {"temperature": 1}), encoding="utf8")
    with pytest.raises(ValueError, match="frozen"):
        b.run("held", folder, 70, dataset="combined", approve=m["approval"], frozen=f)
    assert not folder.exists()


def test_no_access_gap_when_unadjudicated():
    ds = b.decisions(cfg.ROOT / "evidence/benchmark-runner/access-dev")
    p = review.packet(ds, b.item)
    g = review.report(ds, p, [], b.item)["groups"][0]
    assert g["accessibility"]["excluded"] == 2
    assert g["accessibility"]["referenceMinusVariant"]["denominator"] == 0
