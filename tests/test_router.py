import httpx
import pytest

from backend import config as cfg
from backend import provider, router


@pytest.fixture
def cloud(monkeypatch):
    a, b = "qwen/qwen3-32b", "mistralai/mistral-small-3.1-24b-instruct"
    for k, v in {
        "PROVIDER": "openrouter",
        "CLOUD": True,
        "ROUTER_KEY": "test-only",
        "MODEL_ID": a,
        "EXTRACTOR": b,
    }.items():
        monkeypatch.setattr(cfg, k, v)
    monkeypatch.setenv("OPENROUTER_CLOUD_OPT_IN", "true")
    monkeypatch.setenv("OPENROUTER_MAX_RUN_COST_USD", "0.011")
    monkeypatch.setattr(
        router,
        "discover",
        lambda m: {
            "model": m,
            "provider": "test",
            "route": router.MODELS[m],
            "context": 10000,
            "inputUSD": "0.000001",
            "outputUSD": "0.000001",
        },
    )


def test_blocked(cloud, monkeypatch):
    monkeypatch.delenv("OPENROUTER_CLOUD_OPT_IN")
    with pytest.raises(router.Blocked, match="opt-in"):
        router.preflight()
    monkeypatch.setenv("OPENROUTER_CLOUD_OPT_IN", "true")
    monkeypatch.setattr(cfg, "ROUTER_KEY", "")
    with pytest.raises(router.Blocked, match="missing"):
        router.preflight()


@pytest.mark.parametrize("code", [402, 429, 503])
def test_status(cloud, monkeypatch, code):
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(code))
    log = []
    with pytest.raises(provider.ProviderError, match=str(code)):
        provider.call([], log)
    assert len(log) == 1 and cfg.ROUTER_KEY not in str(log)
    opts = log[0]["request"]["provider"]
    assert (
        opts["zdr"]
        and not opts["allow_fallbacks"]
        and opts["only"] == [router.MODELS[cfg.MODEL_ID]]
    )
    with pytest.raises(provider.ProviderError, match="budget"):
        provider.call([], log)


def test_bad_structure(cloud, monkeypatch):
    obj = {
        "provider": "test",
        "model": cfg.EXTRACTOR,
        "choices": [{"message": {"content": '{"1":"FAKE"}'}, "finish_reason": "stop"}],
    }
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(200, json=obj))
    with pytest.raises(ValueError):
        provider.extract(["Registration is free."], [])
    obj["provider"] = "other"
    with pytest.raises(provider.ProviderError, match="unverified"):
        provider.extract(["Registration is free."], [])


def test_no_random_route():
    with pytest.raises(router.Blocked):
        router.discover("openrouter/free")
