"""Synthetic metadata fixtures; no keys, paid inference or human labels."""

import json

import httpx
import pytest
from test_public_demo import public  # noqa: F401 -- shared scoped public transport fixture

from backend import config, readiness, router


@pytest.fixture
def cap(monkeypatch):
    monkeypatch.setattr(config, "ROUTER_KEY", "fixture-not-a-key")
    monkeypatch.setenv("JURY_SPEND_CAP_USD", "5")


@pytest.mark.parametrize(
    "data,code",
    [
        (
            {"limit": None, "limit_remaining": None, "limit_reset": None},
            "KEY_UNLIMITED",
        ),
        ({"limit": 1, "limit_remaining": 1, "limit_reset": "daily"}, "KEY_RESETTING"),
        ({"limit": 1, "limit_remaining": 0, "limit_reset": None}, "KEY_EXHAUSTED"),
        (
            {"limit": 10, "limit_remaining": 1, "limit_reset": None},
            "KEY_LIMIT_TOO_HIGH",
        ),
        ({"limit": 1, "limit_remaining": None, "limit_reset": None}, "CAP_SCHEMA"),
        ({"limit": True, "limit_remaining": 1, "limit_reset": None}, "CAP_SCHEMA"),
        (
            {"limit": float("nan"), "limit_remaining": 1, "limit_reset": None},
            "CAP_SCHEMA",
        ),
    ],
)
def test_typed_cap_rejections(cap, data, code):
    with pytest.raises(router.Blocked) as exc:
        router.key_limits(data)
    assert exc.value.code == code and exc.value.action


@pytest.mark.parametrize(
    "status,code",
    [
        (401, "KEY_UNAUTHORIZED"),
        (402, "CAP_HTTP_402"),
        (403, "CAP_FORBIDDEN"),
        (429, "CAP_RATE_LIMITED"),
        (503, "CAP_HTTP_ERROR"),
    ],
)
def test_metadata_http_failures_safe(cap, monkeypatch, status, code):
    monkeypatch.setattr(
        router.httpx,
        "get",
        lambda *a, **k: httpx.Response(status, json={"debug": "private-secret-debug"}),
    )
    r = readiness.diagnostic()
    assert r["code"] == code and not r["capVerified"] and r["inferenceCalls"] == 0
    assert "private-secret-debug" not in json.dumps(
        r
    ) and config.ROUTER_KEY not in json.dumps(r)


@pytest.mark.parametrize(
    "error,code",
    [
        (httpx.ReadTimeout("private-secret-debug"), "CAP_TIMEOUT"),
        (httpx.ConnectError("private-secret-debug"), "CAP_NETWORK"),
    ],
)
def test_network_causes_are_distinct(cap, monkeypatch, error, code):
    def get(*a, **k):
        raise error

    monkeypatch.setattr(router.httpx, "get", get)
    r = readiness.diagnostic()
    assert r["code"] == code and "private-secret-debug" not in json.dumps(r)


def test_missing_schema_and_invalid_json(cap, monkeypatch):
    for r, code in [
        (httpx.Response(200, text="private-debug"), "CAP_INVALID_JSON"),
        (httpx.Response(200, json={"data": {}}), "CAP_SCHEMA"),
    ]:
        monkeypatch.setattr(router.httpx, "get", lambda *a, response=r, **k: response)
        assert readiness.diagnostic()["code"] == code


def test_valid_cap_not_inferred_account_balance(cap, monkeypatch):
    data = {
        "limit": 5,
        "limit_remaining": 1,
        "limit_reset": None,
        "usage": 4,
        "label": "private-label",
        "key": "private-key",
    }
    monkeypatch.setattr(
        router.httpx, "get", lambda *a, **k: httpx.Response(200, json={"data": data})
    )
    r = readiness.diagnostic()
    assert r["capVerified"] and r["inferenceCalls"] == 0
    assert not {"label", "key"} & r["keyBudget"].keys()
    assert "Not returned" in r["accountBalance"]


def test_showcase_is_published_and_does_not_open_history(public):  # noqa: F811
    r = public.get("/api/demo/recorded-fee")
    assert r.status_code == 200
    d = r.json()
    assert (
        d["recording"]["origin"] == "live_app"
        and d["recheck"]["origin"] == "recorded_recheck"
    )
    assert (
        d["recheck"]["verdict"] == "REVIEW"
        and d["limitedDelivery"]["status"] == "PARTIAL"
    )
    assert d["trace"]["classification"] == "INCONCLUSIVE"
    assert "fixture" == d["officialEvidence"]["observation"]["mode"]
    assert public.get("/api/history").status_code == 401
    assert public.get("/decisions/" + d["recording"]["decisionId"]).status_code == 401
    assert public.get("/api/demo/private").status_code == 403
    assert "calls" not in d["recording"] and "headers" not in d
