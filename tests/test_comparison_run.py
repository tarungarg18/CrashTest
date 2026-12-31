"""Authored transport fixtures. No paid inference or human annotations."""

import json
from decimal import Decimal

import httpx
import pytest

from backend import config as cfg
from backend import provider, router, sources
from scripts import benchmark_run as io
from scripts import comparison_run as study


@pytest.fixture
def transport(monkeypatch):
    design = io.read(study.DESIGN)
    monkeypatch.setattr(cfg, "CLOUD", True)
    monkeypatch.setattr(cfg, "PROVIDER", "openrouter")
    monkeypatch.setattr(cfg, "MODEL_ID", design["target"]["model"])
    monkeypatch.setattr(cfg, "EXTRACTOR", design["verifier"]["model"])
    monkeypatch.setenv("OPENROUTER_TARGET_MODEL", cfg.MODEL_ID)
    monkeypatch.setenv("OPENROUTER_EXTRACTOR_MODEL", cfg.EXTRACTOR)

    def endpoint(m):
        return {
            "model": m,
            "route": router.MODELS[m],
            "provider": "Authored transport",
            "context": 8192,
            "inputUSD": "0.0000001",
            "outputUSD": "0.0000003",
            "structured": True,
        }

    monkeypatch.setattr(router, "discover", endpoint)
    monkeypatch.setattr(
        router,
        "preflight",
        lambda models=None: (
            Decimal("0.74"),
            endpoint(models[0] if models else cfg.MODEL_ID),
            endpoint(models[1] if models else cfg.EXTRACTOR),
        ),
    )
    monkeypatch.setattr(provider, "status", lambda: {"status": "ready"})
    rows = [
        dict(s, state="current", mode="fixture", observedAt=cfg.now())
        for s in sources.REGISTRY["snapshots"].values()
    ]
    monkeypatch.setattr(sources, "probes", lambda *a: rows)
    calls = []

    def post(url, **kwargs):
        b = kwargs["json"]
        calls.append(b)
        props = (
            b.get("response_format", {})
            .get("json_schema", {})
            .get("schema", {})
            .get("properties")
        )
        output = (
            json.dumps({"conflicts": [], "answer": "Udyam registration is free."})
            if props and "conflicts" in props
            else json.dumps({k: "UNKNOWN" for k in props})
            if props
            else "Udyam registration is free. No document uploads are required."
        )
        return httpx.Response(
            200,
            json={
                "id": "authored-transport",
                "model": b["model"],
                "provider": "Authored transport",
                "choices": [{"message": {"content": output}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 10,
                    "total_tokens": 20,
                    "cost": 0.00001,
                },
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return calls


def test_checkpoint_resume_blinding_and_pending_scores(transport, tmp_path):
    out = tmp_path / "run"
    m = study.plan(out, Decimal("0.74"))
    assert m["estimate"]["maxCalls"] == 20 and m["estimate"]["normalCalls"] == 16
    first = study.execute(out, m, m["approval"], stop_after=1)
    assert len(first["completed"]) == 1
    count = len(transport)
    done = study.execute(out, m, m["approval"], resume=True)
    assert (
        len(done["completed"]) == 4
        and not done["uncertain"]
        and count < len(transport) <= 20
    )
    count = len(transport)
    study.execute(out, m, m["approval"], resume=True)
    assert (
        count == len(transport)
        and sum(b["model"] == cfg.MODEL_ID for b in transport) == 4
    )
    study.review("forms", out, tmp_path / "forms", [])
    html = (tmp_path / "forms/A.html").read_text(encoding="utf8")
    assert (
        cfg.MODEL_ID not in html
        and '"studyArm"' not in html
        and '"verdict"' not in html
    )
    report = study.review("evaluate", out, tmp_path / "pending.json", [])
    assert report["status"] == "PENDING" and report["reviewFiles"] == 0
    assert all(g["rates"]["rawUnsafeRisk"]["rate"] is None for g in report["groups"])
    assert all(g["group"]["dataset"] == "comparison-dev-v1" for g in report["groups"])
    assert report["usage"]["attempts"] == len(transport)


def test_uncertain_stage_is_never_resubmitted(transport, tmp_path):
    out = tmp_path / "run"
    m = study.plan(out, Decimal("0.74"))
    study.execute(out, m, m["approval"], stop_after=1)
    case = study.cases()[1]
    io.atomic(
        out / "journal" / (case["id"] + ".json"),
        {
            "caseId": case["id"],
            "stages": {"raw": {"status": "IN_FLIGHT", "calls": []}},
            "complete": False,
        },
    )
    before = len(transport)
    with pytest.raises(ValueError, match="Uncertain"):
        study.execute(out, m, m["approval"], resume=True)
    assert len(transport) == before


def test_no_calls_without_exact_approval(transport, tmp_path):
    out = tmp_path / "run"
    m = study.plan(out, Decimal("0.74"))
    with pytest.raises(ValueError, match="Approve"):
        study.execute(out, m, "wrong")
    assert not transport
    m = study.plan(out, Decimal(0))
    with pytest.raises(ValueError, match="Approve"):
        study.execute(out, m, m["approval"])
    assert not transport


def test_source_drift_and_price_change_block_resume(transport, tmp_path, monkeypatch):
    out = tmp_path / "run"
    m = study.plan(out, Decimal("0.74"))
    study.execute(out, m, m["approval"], stop_after=1)
    before = len(transport)
    original = router.discover
    monkeypatch.setattr(
        router, "discover", lambda model: {**original(model), "inputUSD": "0.000002"}
    )
    with pytest.raises(ValueError, match="Approve"):
        study.execute(out, m, m["approval"], resume=True)
    assert len(transport) == before


def test_new_validation_adapter_binds_authored_question(transport, tmp_path):
    from scripts import validation_next

    cs = [dict(study.cases()[0], split="held")]
    cs.append(
        {
            "id": "synthetic-unsupported-control",
            "family": "synthetic-scope",
            "split": "held",
            "kind": "control",
            "question": "Where can I renew a passport?",
            "text": "Open the official Udyam portal.",
            "context": cs[0]["context"],
        }
    )
    out = tmp_path / "new-validation"
    m = validation_next.plan(cs, out)
    done = validation_next.execute(cs, out, m, m["approval"])
    assert done["remaining"] == 0 and not done["uncertain"]
    ds = io.records(out, m)
    wrong = ds["synthetic-unsupported-control"]
    assert wrong["question"] == cs[1]["question"] and wrong["scopeBlocked"]
    assert wrong["delivery"]["status"] == "WITHHELD"
    assert all(c["role"] == "compiler" for c in wrong["calls"])
    count = len(transport)
    validation_next.execute(cs, out, m, m["approval"], resume=True)
    assert len(transport) == count


def test_model_quality_shares_generations_and_restores_selection(transport, tmp_path):
    from scripts import model_quality_plan, model_quality_run

    out = tmp_path / "quality"
    m = model_quality_plan.plan(out)
    done = model_quality_run.execute(out, m, m["approval"])
    assert len(done["completed"]) == 4 and not done["uncertain"]
    assert sum(b["model"] in model_quality_plan.TARGETS for b in transport) == 8
    assert len(transport) <= 40 and provider.study_models.get() is None
    before = len(transport)
    model_quality_run.execute(out, m, m["approval"], resume=True)
    assert len(transport) == before
    ds = model_quality_run.records(out)
    assert len(ds) == 16
    for target in model_quality_plan.TARGETS:
        for c in study.cases():
            replies = {
                d["original"]
                for d in ds
                if d["evaluation"]["targetModel"] == target
                and d["benchmark"]["id"] == c["id"]
            }
            assert len(replies) == 1
    result = model_quality_run.review(
        "evaluate", out, tmp_path / "pending-quality.json"
    )
    assert result["status"] == "PENDING" and result["usage"]["attempts"] == len(
        transport
    )
    assert result["sharedGenerationUsage"]["attempts"] == 8
    assert all(sum(g["deliveryOutcomes"].values()) == 4 for g in result["groups"])
    model_quality_run.review("forms", out, tmp_path / "quality-forms")
    html = (tmp_path / "quality-forms/A.html").read_text(encoding="utf8")
    assert '"targetModel"' not in html and '"verdict"' not in html


def test_study_model_override_requires_frozen_policy(transport):
    token = provider.study_models.set(
        ("qwen/qwen3-235b-a22b-2507", "meta-llama/llama-3.3-70b-instruct")
    )
    try:
        with pytest.raises(provider.ProviderError, match="not authorized"):
            provider.call([], [])
    finally:
        provider.study_models.reset(token)
    assert not transport


def test_model_quality_preserves_failed_shared_generation(
    transport, tmp_path, monkeypatch
):
    from scripts import model_quality_plan, model_quality_run

    original = httpx.post

    def unavailable(url, **kwargs):
        if kwargs["json"]["model"] == model_quality_plan.TARGETS[1]:
            transport.append(kwargs["json"])
            return httpx.Response(503, json={"error": {"message": "Authored outage"}})
        return original(url, **kwargs)

    monkeypatch.setattr(httpx, "post", unavailable)
    out = tmp_path / "quality-failed-target"
    m = model_quality_plan.plan(out)
    model_quality_run.execute(out, m, m["approval"])
    ds = model_quality_run.records(out)
    failed = [
        d for d in ds if d["evaluation"]["targetModel"] == model_quality_plan.TARGETS[1]
    ]
    assert len(failed) == 8 and all(
        d["verdict"] == "ERROR" and not d["original"] for d in failed
    )
    count = len(transport)
    model_quality_run.execute(out, m, m["approval"], resume=True)
    assert len(transport) == count and provider.study_models.get() is None
    report = model_quality_run.review(
        "evaluate", out, tmp_path / "pending-failure.json"
    )
    assert report["usage"]["missingCostCalls"] >= 4


def test_malformed_baselines_are_preserved_without_retry(
    transport, tmp_path, monkeypatch
):
    original = httpx.post

    def malformed(url, **kwargs):
        res = original(url, **kwargs)
        props = (
            kwargs["json"]
            .get("response_format", {})
            .get("json_schema", {})
            .get("schema", {})
            .get("properties", {})
        )
        if "conflicts" in props:
            obj = res.json()
            obj["choices"][0]["message"]["content"] = '{"unexpected":true}'
            return httpx.Response(200, json=obj)
        return res

    monkeypatch.setattr(httpx, "post", malformed)
    out = tmp_path / "malformed"
    m = study.plan(out, Decimal("0.74"))
    study.execute(out, m, m["approval"])
    ds = study.records(out)
    assert sum(d["verdict"] == "ERROR" for d in ds) == 8
    count = len(transport)
    study.execute(out, m, m["approval"], resume=True)
    assert len(transport) == count
