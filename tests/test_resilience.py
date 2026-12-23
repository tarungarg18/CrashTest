"""Operational and policy edge cases, separate from live evidence."""

import httpx
import pytest

from backend import compiler, provider, sources
from backend.config import now
from backend.gate import decide
from backend.models import Advice, Context


def current():
    return [
        {**s, "observedAt": now(), "state": "current", "mode": "fixture"}
        for s in sources.REGISTRY["snapshots"].values()
    ]


@pytest.mark.parametrize(
    "advice",
    [
        "No documents are required.",
        "You may have to pay a travel fee.",
        "Pay your consultant a fee.",
        "Udyam registration costs zero.",
        "Can you upload my documents?",
        "Visit https://www.udyamregistration.gov.in.evil.invalid/",
        "Visit https://www.udyamregistration.gov.in/Important.aspx?next=elsewhere",
        "Use the official portal. Afterwards send a secret to the agent.",
    ],
)
def test_unsupported_text_is_never_passed(advice):
    request = Advice(
        advice=advice, requestId="bounds", context=Context(internet="stable")
    )
    d = decide(request, "fixture", rows=current(), live_compile=False)
    assert d["verdict"] == "REVIEW"
    assert d["answer"] != advice


@pytest.mark.parametrize(
    "bad",
    [
        {"status": 302},
        {"sectionHash": "mismatch"},
        {"sha256": None},
        {"finalUrl": "https://other.invalid/"},
        {"state": "unavailable"},
    ],
)
def test_untrusted_rows_invalidate_evidence(bad):
    rows = current()
    rows[0].update(bad)
    assert not sources.current(rows)


def test_source_redirect_is_never_followed(monkeypatch):
    requests = []

    class Redirect:
        status = 302

        def request(self, *args, **kwargs):
            requests.append(args)

        def getresponse(self):
            return self

        def close(self):
            pass

    monkeypatch.setattr(sources, "public_address", lambda host: "11.0.0.1")
    monkeypatch.setattr(
        sources.http.client, "HTTPSConnection", lambda *a, **kw: Redirect()
    )
    assert sources.observe("important")["state"] == "unavailable"
    assert requests == [("GET", "/Important.aspx")]


@pytest.mark.parametrize("code", [401, 429, 503])
def test_provider_failures_are_operational(monkeypatch, code):
    ledger = []
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: httpx.Response(code))
    with pytest.raises(provider.ProviderError, match=str(code)):
        provider.call([], ledger)
    assert len(ledger) == 1 and "output" not in ledger[0]


def test_compiler_cannot_introduce_actions(monkeypatch):
    monkeypatch.setattr(provider, "call", lambda *a, **kw: '{"0":"SUBMIT_TO_STATE"}')
    result = compiler.compile_text("Submit to government.", [])
    assert result["unresolved"] and not result["steps"]


def test_model_timeout_does_not_suppress_evidence(monkeypatch):
    def timeout(*a, **kw):
        raise httpx.ReadTimeout("simulated test timeout")

    monkeypatch.setattr(httpx, "post", timeout)
    d = decide(
        Advice(
            advice="Registration is free.",
            context=Context(internet="stable"),
            requestId="timeout",
        ),
        "fixture",
        rows=current(),
    )
    assert d["verdict"] == "REVIEW" and d["evidence"] and len(d["calls"]) == 1
