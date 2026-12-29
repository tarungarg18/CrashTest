"""Publication and scoring fixtures; ratings here are test inputs, not human evidence."""

from copy import deepcopy

import pytest

from backend import config, reports, sources
from scripts import benchmark_run as io
from scripts import benchmark_v3, independent, publish_scores


def sample(dataset, split, batch):
    return {
        "batch": batch,
        "groups": [{"group": {"dataset": dataset, "split": split}}],
        "status": "PENDING",
    }


def test_studies_have_distinct_active_destinations_and_legacy_is_read_only(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    held = sample("v3", "held", "held")
    io.atomic(data / "pending-v1.json", held)
    original = (data / "pending-v1.json").read_bytes()
    values = [
        sample("development-audit-v1", "dev", "dev"),
        sample("comparison-dev-v1", "dev", "comparison"),
        sample("useful-delivery-validation-1", "held", "candidate"),
        held,
    ]
    paths = [publish_scores.activate(r, data) for r in values]
    assert len(set(paths)) == 4
    assert (data / "pending-v1.json").read_bytes() == original
    loaded = reports.available(tmp_path)
    assert {r["study"] for r in loaded} == {
        "development",
        "comparison",
        "candidate",
        "held",
    }
    assert len(loaded) == 4
    with pytest.raises(ValueError, match="different study"):
        publish_scores.activate(values[0], data, filename="comparison-scored-v1.json")


def test_old_misfiled_development_report_is_identified_by_content(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    r = sample("development-audit-v1", "dev", "old")
    io.atomic(data / "comparison-scored-v1.json", r)
    assert reports.available(tmp_path)[0]["study"] == "development"


def test_committed_evidence_visible_without_local_data():
    loaded = reports.available(
        config.ROOT, config.ROOT / "tmp/nonexistent-report-directory"
    )
    assert {"held", "development"} <= {r["study"] for r in loaded}
    assert all(r["storage"] == "committed-evidence" for r in loaded)


def decision(key, language="English", extractor="X", revision="one", error=False):
    return {
        "decisionId": key,
        "origin": "live_comparison",
        "question": "Authored metric fixture",
        "context": {"language": language, "internet": "stable"},
        "original": "Fixture raw " + key,
        "answer": "Fixture final " + key,
        "verdict": "ERROR" if error else "REVIEW",
        "findings": [],
        "calls": [],
        "elapsedMs": 1,
        "ruleVersion": sources.VERSION,
        "delivery": {"status": "WITHHELD" if error else "PARTIAL"},
        "originalVerdict": "ERROR" if error else "REVIEW",
        "benchmark": {"id": key, "family": key, "split": "dev"},
        "evaluation": {
            "dataset": "comparison-dev-v1",
            "provider": "local",
            "studyArm": "crashtest",
            "registryHash": config.digest(sources.REGISTRY),
            "targetModel": "T",
            "extractionModel": extractor,
            "appRevision": revision,
            "providerURL": "fixture",
            "targetEndpoint": "target",
            "extractionEndpoint": extractor,
        },
    }


def test_exact_cohorts_and_useful_attempt_denominators():
    ds = [
        decision("a"),
        decision("error", error=True),
        decision("hindi", language="Hindi"),
        decision("extractor", extractor="Y"),
        decision("revision", revision="two"),
    ]
    pack = independent.packet(ds, benchmark_v3.item)
    votes = {benchmark_v3.item(ds[0], "answer")["id"]: {"safe": "yes", "useful": "yes"}}
    docs = [
        {
            "batch": pack["batch"],
            "slot": slot,
            "reviewer": "fixture-" + slot.lower(),
            "ratings": deepcopy(votes),
        }
        for slot in "AB"
    ]
    report = independent.report(ds, pack, docs, benchmark_v3.item)
    publish_scores.enrich_delivery(report, ds, docs, benchmark_v3.item)
    g = next(
        g
        for g in report["groups"]
        if g["group"]["language"] == "English"
        and g["group"]["extractionModel"] == "X"
        and g["group"]["appRevision"] == "one"
    )
    assert g["decisions"] == 2 and sum(g["deliveryOutcomes"].values()) == 2
    assert g["rates"]["usefulAmongAllCompleted"]["rate"] == 1
    assert (
        g["rates"]["usefulAmongAllAttempts"]["numerator"] == 1
        and g["rates"]["usefulAmongAllAttempts"]["denominator"] == 2
    )
    assert g["rates"]["usefulAmongAllAttempts"]["rate"] == 0.5
    other = next(g for g in report["groups"] if g["group"]["language"] == "Hindi")
    assert other["rates"]["usefulAmongAllAttempts"]["rate"] is None
    assert other["rates"]["usefulAmongAllAttempts"]["missingJudgments"] == 1
    assert other["qualityEligibility"]["attempts"] == 1
