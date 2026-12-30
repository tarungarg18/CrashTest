"""Fail-closed OpenRouter adapter. No untrusted text in discovery requests."""

import os
import time
from contextvars import ContextVar
from decimal import Decimal, InvalidOperation

import httpx

from . import config as cfg

BASE = "https://openrouter.ai/api/v1"
MODELS = {
    "qwen/qwen3-32b": "deepinfra/fp8",
    "mistralai/mistral-small-3.1-24b-instruct": "cloudflare",
    "qwen/qwen3-235b-a22b-2507": "deepinfra/fp8",
    "meta-llama/llama-3.3-70b-instruct": "deepinfra/turbo",
}
run_ledger = ContextVar("reservations", default=None)
cache = {}


class Blocked(Exception):
    pass


def discover(model):
    if model not in MODELS:
        raise Blocked("model outside reviewed catalog")
    tag = MODELS[model]
    row = cache.get(model)
    if row and time.monotonic() - row[0] < 300:
        return row[1]
    try:
        for attempt in range(2):
            try:
                response = httpx.get(
                    f"{BASE}/models/{model}/endpoints", timeout=8, trust_env=False
                )
                break
            except httpx.ConnectError:
                if attempt:
                    raise
        response.raise_for_status()
        ep = next(e for e in response.json()["data"]["endpoints"] if e["tag"] == tag)
        if not {"structured_outputs", "temperature", "max_tokens"} <= set(
            ep["supported_parameters"]
        ):
            raise Blocked("required parameters unsupported")
        price = ep["pricing"]
        info = {
            "model": model,
            "route": tag,
            "provider": ep["provider_name"],
            "context": int(ep["context_length"]),
            "inputUSD": price["prompt"],
            "outputUSD": price["completion"],
            "checkedAt": cfg.now(),
            "structured": True,
        }
        if (
            info["context"] < 8192
            or any(
                not Decimal(info[k]).is_finite() or Decimal(info[k]) < 0
                for k in ("inputUSD", "outputUSD")
            )
            or Decimal(price.get("request", "0")) != 0
        ):
            raise Blocked("unsupported endpoint rates or context")
        cache[model] = (time.monotonic(), info)
        return info
    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
        StopIteration,
        InvalidOperation,
    ) as exc:
        raise Blocked("endpoint unavailable or incompatible") from exc


def preflight(models=None):
    if os.getenv("OPENROUTER_CLOUD_OPT_IN", "false").lower() != "true":
        raise Blocked("cloud opt-in required")
    if not cfg.ROUTER_KEY:
        raise Blocked("missing OpenRouter key")
    if cfg.PUBLIC:
        key_limits()
    try:
        cap = Decimal(os.getenv("OPENROUTER_MAX_RUN_COST_USD", "0"))
    except InvalidOperation:
        raise Blocked("invalid budget")
    if not cap.is_finite() or cap <= 0:
        raise Blocked("positive USD cap required")
    target, extractor = models or (cfg.MODEL_ID, cfg.EXTRACTOR)
    return cap, discover(target), discover(extractor)


def key_limits():
    """Read-only safeguard. A non-resetting provider cap survives instance loss."""
    try:
        response = httpx.get(
            f"{BASE}/key",
            headers={"Authorization": "Bearer " + cfg.ROUTER_KEY},
            timeout=8,
            trust_env=False,
        )
        if response.status_code != 200:
            raise Blocked(
                "Provider access unavailable; operator must check key access and credits."
            )
        data = response.json()["data"]
        limit = Decimal(str(data.get("limit")))
        remaining = Decimal(str(data.get("limit_remaining")))
        maximum = Decimal(os.getenv("JURY_SPEND_CAP_USD", "0"))
        if (
            not limit.is_finite()
            or limit <= 0
            or limit > maximum
            or not remaining.is_finite()
            or remaining <= 0
            or data.get("limit_reset") is not None
        ):
            raise Blocked(
                "A positive, non-resetting OpenRouter key spending cap with remaining credit is required."
            )
        return {
            k: data.get(k) for k in ("limit", "limit_remaining", "limit_reset", "usage")
        }
    except (httpx.HTTPError, ValueError, KeyError, TypeError, InvalidOperation) as exc:
        raise Blocked(
            "Unable to verify independent provider spending cap; AI requests are disabled."
        ) from exc


def prepare(body, ledger, *, models=None):
    cap, target, extractor = preflight(models=models) if models else preflight()
    ep = extractor if "response_format" in body else target
    if body["model"] != ep["model"]:
        raise Blocked("model mismatch")
    a, b = Decimal(ep["inputUSD"]), Decimal(ep["outputUSD"])
    reserve = a * ep["context"] + b * body["max_tokens"]
    used = sum(Decimal(str(r.get("reservedUSD", 0))) for r in ledger)
    reservations = run_ledger.get()
    if reservations is not None:
        used = sum(reservations)
    if reserve + used > cap:
        raise Blocked("USD reservation exceeds budget")
    if reservations is not None:
        reservations.append(reserve)
    body["provider"] = {
        "only": [ep["route"]],
        "allow_fallbacks": False,
        "require_parameters": True,
        "data_collection": "deny",
        "zdr": True,
        "max_price": {"prompt": float(a * 1000000), "completion": float(b * 1000000)},
    }
    return {"reservedUSD": str(reserve), "endpoint": ep}
