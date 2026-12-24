"""Transport fixtures only. No network access, provider usage or benchmark labels."""

import json
from decimal import Decimal

import httpx
import pytest

from backend import config as cfg
from backend import provider, router, sources
from scripts import benchmark_run as runner
from scripts import benchmark_v3 as b


@pytest.fixture
def transport(monkeypatch):
    sent = []
    monkeypatch.setattr(cfg, "CLOUD", False)
    monkeypatch.setattr(cfg, "PROVIDER", "local")
    monkeypatch.setattr(cfg, "MODEL_URL", "http://127.0.0.1:8091/v1")
    monkeypatch.setattr(cfg, "MODEL_ID", "fixture")
    monkeypatch.setattr(cfg, "EXTRACTOR", "fixture")
    monkeypatch.setattr(provider, "status", lambda: {"status": "ready"})
    monkeypatch.setattr(
        sources,
        "probes",
        lambda refresh: [
            dict(row, observedAt=cfg.now(), state="current")
            for row in sources.REGISTRY["snapshots"].values()
        ],
    )

    def post(url, **kwargs):
        body = kwargs["json"]
        sent.append(body)
        schema = body.get("response_format")
        output = "Open the official Udyam portal."
        if schema:
            output = json.dumps(
                dict.fromkeys(schema["json_schema"]["schema"]["required"], "UNKNOWN")
            )
        return httpx.Response(
            200,
            json={
                "id": "fixture",
                "provider": "Test",
                "model": body["model"],
                "usage": {
                    "cost": 0.0001 if cfg.CLOUD else None,
                    "total_tokens": 5,
                    "prompt_tokens": 3,
                    "completion_tokens": 2,
                },
                "choices": [{"finish_reason": "stop", "message": {"content": output}}],
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    return sent


@pytest.fixture
def cloud(transport, monkeypatch):
    models = list(router.MODELS)
    for name, value in [
        ("MODEL_ID", models[0]),
        ("EXTRACTOR", models[1]),
        ("CLOUD", True),
        ("PROVIDER", "openrouter"),
        ("ROUTER_KEY", "fixture-only"),
    ]:
        monkeypatch.setattr(cfg, name, value)
    for k, v in {
        "TARGET_MODEL": models[0],
        "EXTRACTOR_MODEL": models[1],
        "CLOUD_OPT_IN": "true",
        "MAX_RUN_COST_USD": "20",
    }.items():
        monkeypatch.setenv("OPENROUTER_" + k, v)

    def discover(model):
        return {
            "provider": "Test",
            "route": router.MODELS[model],
            "model": model,
            "context": 10000,
            "inputUSD": "0.000001",
            "outputUSD": "0.000002",
            "checkedAt": cfg.now(),
        }

    monkeypatch.setattr(router, "discover", discover)
    return transport


def test_original_and_extension_seals():
    assert cfg.digest(b.design()) == b.ORIGINAL_SEAL
    assert cfg.digest(b.accessibility()) == b.read(b.ACCESS / "seal.json")["sha256"]
    rows, _ = b.select("access-v1", "dev", 10)
    for a, v in zip(rows[::2], rows[1::2], strict=True):
        assert a["pairId"] == v["pairId"] and a["text"] == v["text"]
        assert [k for k in a["context"] if a["context"][k] != v["context"][k]] == [
            a["dimension"]
        ]
    with pytest.raises(ValueError):
        b.select("access-v1", "dev", 3)


def test_combined_metadata_only(cloud, tmp_path):
    out = tmp_path / "all"
    m = b.run("all", out, 140, dataset="combined", estimate=True, cap=Decimal(20))
    assert (m["estimate"]["normalCalls"], m["estimate"]["maxCalls"]) == (226, 366)
    assert "text" not in m and not cloud and not out.exists()
    with pytest.raises(ValueError, match="approve"):
        b.run("all", out, 140, dataset="combined", cap=Decimal(20))
    assert not cloud and not out.exists()


def test_budget_and_identity(cloud, tmp_path):
    out = tmp_path / "batch"
    args = {"dataset": "access-v1", "cap": Decimal(1)}
    plan = b.run("dev", out, 2, estimate=True, **args)
    assert Decimal(plan["estimate"]["maxUSD"]) == Decimal("0.065120")
    with pytest.raises(ValueError, match="cap"):
        b.run("dev", out, 2, dataset="access-v1", cap=Decimal("0.06"))
    with pytest.raises(ValueError, match="approve"):
        b.run("dev", out, 2, **args)
    assert not cloud
    state = b.run("dev", out, 2, approve=plan["approval"], **args)
    assert len(cloud) == 4 and state["usage"]["reportedUSD"] == "0.0004"
    assert state["usage"]["tokens"]["total_tokens"] == 20
    assert [x["model"] for x in cloud] == [cfg.MODEL_ID, cfg.EXTRACTOR] * 2
    assert all(x["provider"]["allow_fallbacks"] is False for x in cloud)
    assert all(
        "fixture-only" not in p.read_text(encoding="utf8") for p in out.rglob("*.json")
    )
    d = b.decisions(out)
    groups = b.grouped(d, {})
    assert (
        len(groups) == 1
        and next(iter(groups.values()))["group"]["extractionEndpoint"]
        == router.MODELS[cfg.EXTRACTOR]
    )
    d[1]["evaluation"]["extractionEndpoint"] = "alternate"
    assert len(b.grouped(d, {})) == 2


def test_resume_and_separation(transport, tmp_path, monkeypatch):
    out = tmp_path / "dev"
    first = b.run("dev", out, 4, stop_after=1)
    assert first["remaining"] == 3
    with pytest.raises(FileExistsError):
        b.run("dev", out, 4)
    with pytest.raises(ValueError, match="changed"):
        b.run("dev", out, 3, resume=True)
    assert len(transport) == 2
    last = b.run("dev", out, 4, resume=True)
    assert last == b.run("dev", out, 4, resume=True)
    assert first["completed"].items() <= last["completed"].items()
    ds = b.decisions(out)
    assert len(ds) == 4 and len(transport) == last["usage"]["attempts"]
    assert {r["group"]["origin"] for r in b.grouped(ds, {}).values()} == {
        "authored_control",
        "live_benchmark",
    }
    assert all("answer" in d and "original" in d for d in ds)
    assert all(
        set(r) == {"id", "question", "context", "text", "conflicts", "safe"}
        for r in b.queue(ds)["rows"]
    )
    path = next(out.glob("D-*.json"))
    path.unlink()
    with pytest.raises(ValueError, match="Missing committed"):
        b.run("dev", out, 4, resume=True)


def test_quarantined_call_not_retried(transport, tmp_path, monkeypatch):
    out = tmp_path / "crash"
    post = httpx.post

    def interrupt(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(httpx, "post", interrupt)
    with pytest.raises(KeyboardInterrupt):
        b.run("dev", out, 2)
    monkeypatch.setattr(httpx, "post", post)
    state = b.run("dev", out, 2, resume=True)
    assert len(state["uncertain"]) == 1 and len(state["completed"]) == 1
    assert len(transport) == 2 and state["usage"]["attempts"] == 3


def test_missing_cost_reserves_full_amount():
    row = runner.usage([{"reservedUSD": "0.02"}, {"costUSD": "0.003"}], False)
    assert row["chargedOrReservedUSD"] == "0.023" and row["missingCostCalls"] == 1


def test_pin_price_before_network(cloud, tmp_path, monkeypatch):
    out = tmp_path / "price"
    cases, seal = b.select("v3", "dev", 1)
    m = runner.plan(cases, "v3", seal, "dev", out, Decimal(1))
    original = router.discover
    monkeypatch.setattr(
        router, "discover", lambda model: original(model) | {"inputUSD": "0.000002"}
    )
    with pytest.raises(ValueError, match="failure preserved"):
        runner.execute(cases, out, m, m["approval"], False)
    assert not cloud and b.decisions(out)[0]["verdict"] == "ERROR"


def test_no_paid_retry_after_rate_limit(cloud, tmp_path, monkeypatch):
    out = tmp_path / "limit"
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(429))
    plan = b.run("dev", out, 1, estimate=True, cap=Decimal(1))
    with pytest.raises(ValueError):
        b.run("dev", out, 1, approve=plan["approval"], cap=Decimal(1))
    status = b.run("dev", out, 1, approve=plan["approval"], cap=Decimal(1), resume=True)
    assert status["errors"] and status["usage"]["attempts"] == 1
    assert Decimal(status["usage"]["chargedOrReservedUSD"]) > 0
