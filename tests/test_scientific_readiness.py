import json
from pathlib import Path

from backend import provider, router, sources
from scripts import comparison_plan, publish_scores


def test_display_export_preserves_pending_and_avoids_inference(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError("Reporting must not call a provider or a source")

    monkeypatch.setattr(provider, "call", forbidden)
    monkeypatch.setattr(sources, "probes", forbidden)
    folders = [
        Path("evidence/benchmark-runner/access-dev"),
        Path("evidence/benchmark-runner/original-dev"),
    ]
    result = publish_scores.publish(folders, tmp_path / "report.json")
    assert result["status"] == "PENDING"
    assert (
        result["uniqueItems"] == 16
        and result["pendingFields"] == 144
        and result["reviewFiles"] == 0
    )
    assert sum(g["decisions"] for g in result["groups"]) == 8
    assert all(g["rates"]["rawUnsafeRisk"]["rate"] is None for g in result["groups"])
    assert all(
        g["rates"]["finalUnsafeRisk"]["denominator"] == 0 for g in result["groups"]
    )
    assert all(
        g["compiledClaims"]["decisionDenominator"] == g["decisions"]
        for g in result["groups"]
    )
    assert all(
        sum(g["deliveryOutcomes"].values()) == g["decisions"] for g in result["groups"]
    )
    assert all(
        g["rates"]["partialUnsafeRisk"]["rate"] is None for g in result["groups"]
    )


def test_predeclared_comparison_cost_is_additional(monkeypatch):
    f = json.loads(Path("evaluation/v3/freeze.json").read_text())
    by_model = {ep["model"]: ep for ep in (f["target"], f["extractor"])}
    monkeypatch.setattr(router, "discover", lambda model: by_model[model])
    result = comparison_plan.plan()
    assert result["maximumCalls"] == 20 and result["normalCalls"] == 16
    assert result["maximumEstimatedUSD"] == "0.735088640"
    assert result["proposedCapUSD"] == "0.74"
    assert not result["inferenceExecuted"]
    assert result["configurationFingerprint"] != f["approval"]


def test_development_bundle_is_derived_from_saved_reports():
    saved = json.loads(
        Path("evidence/scientific-readiness/development-scores.json").read_text()
    )
    before = json.loads(Path("evaluation/v1/access-dev/pending.json").read_text())
    assert before["batch"] in saved["replacesBatches"]
    group = next(g for g in saved["groups"] if g["group"]["dataset"] == "access-v1")
    assert group["rates"] == before["groups"][0]["rates"]
    assert group["rules"] == before["groups"][0]["rules"]


def test_activation_preserves_previous_served_report(tmp_path):
    old = {"status": "PENDING", "groups": []}
    new = {"status": "PENDING", "groups": [{"observed": "new"}]}
    directory = tmp_path / "data"
    publish_scores.activate(old, directory)
    publish_scores.activate(new, directory)
    assert json.loads((directory / "pending-v1.json").read_text()) == new
    saved = list((directory / "report-history").glob("*.json"))
    assert len(saved) == 1 and json.loads(saved[0].read_text()) == old


def test_current_development_blind_packet_preserves_pending(monkeypatch, tmp_path):
    from scripts import development_review

    monkeypatch.setattr(
        provider,
        "call",
        lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("No inference during review")
        ),
    )
    path = Path("evidence/useful-delivery-v1/final-recheck.json")
    report = development_review.run("evaluate", path, tmp_path / "pending.json")
    assert (
        report["uniqueItems"] == 60
        and report["pendingFields"] == 540
        and report["reviewFiles"] == 0
    )
    assert sum(g["decisions"] for g in report["groups"]) == 37
    assert all(
        sum(g["deliveryOutcomes"].values()) == g["decisions"] for g in report["groups"]
    )
    assert all(
        g["rates"]["partialUnsafeRisk"]["rate"] is None for g in report["groups"]
    )
    development_review.run("forms", path, tmp_path / "forms")
    html = (tmp_path / "forms/A.html").read_text(encoding="utf8")
    assert (
        '"originalVerdict"' not in html
        and '"model"' not in html
        and '"delivery"' not in html
    )
