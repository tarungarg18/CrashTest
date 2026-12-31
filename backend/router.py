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
    def __init__(
        self,
        message,
        code="PROVIDER_NOT_READY",
        action="Ask the operator to check the configured provider and pinned routes.",
    ):
        super().__init__(message)
        self.code = code
        self.action = action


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
        raise Blocked(
            "missing OpenRouter key",
            "KEY_MISSING",
            "Set OPENROUTER_API_KEY in Render's secret environment and redeploy. Never paste it into chat.",
        )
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


def read_key_metadata():
    """Read only. Never return key labels, authorization headers or raw errors."""
    if not cfg.ROUTER_KEY:
        raise Blocked(
            "No provider key is configured.",
            "KEY_MISSING",
            "Set OPENROUTER_API_KEY in Render's secret environment, then redeploy. Never paste it into chat.",
        )
    try:
        response = httpx.get(
            f"{BASE}/key",
            headers={"Authorization": "Bearer " + cfg.ROUTER_KEY},
            timeout=8,
            trust_env=False,
        )
    except httpx.TimeoutException as exc:
        raise Blocked(
            "Provider spending-cap check timed out; AI is disabled.",
            "CAP_TIMEOUT",
            "Retry the status check. If it persists, check Render outbound access to https://openrouter.ai/api/v1/key.",
        ) from exc
    except httpx.HTTPError as exc:
        raise Blocked(
            "Provider spending-cap network check failed; AI is disabled.",
            "CAP_NETWORK",
            "Check Render outbound DNS/TLS access to https://openrouter.ai/api/v1/key; retry after restoring connectivity.",
        ) from exc
    if response.status_code != 200:
        code, action = {
            401: (
                "KEY_UNAUTHORIZED",
                "Replace the invalid or revoked OPENROUTER_API_KEY in Render's secret environment and redeploy.",
            ),
            402: (
                "CAP_HTTP_402",
                "Check OpenRouter account credits, key allowance and in-flight spending in the dashboard. The exact account cause is not known.",
            ),
            403: (
                "CAP_FORBIDDEN",
                "Check this key's access permissions and enforced budgets in OpenRouter. Do not replace it with a management key in the app.",
            ),
            429: (
                "CAP_RATE_LIMITED",
                "Wait and retry the read-only status check; do not repeatedly submit AI requests.",
            ),
        }.get(
            response.status_code,
            (
                "CAP_HTTP_ERROR",
                "Check the OpenRouter service status and retry the read-only status check.",
            ),
        )
        raise Blocked(
            f"Provider spending-cap check returned HTTP {response.status_code}; AI is disabled.",
            code,
            action,
        )
    try:
        data = response.json()["data"]
    except (ValueError, KeyError, TypeError) as exc:
        raise Blocked(
            "Provider key metadata was unreadable; AI is disabled.",
            "CAP_INVALID_JSON",
            "Run the safe operator diagnostic and inspect provider metadata access. Do not share raw responses or headers.",
        ) from exc
    if (
        not isinstance(data, dict)
        or not {"limit", "limit_remaining", "limit_reset"} <= data.keys()
    ):
        raise Blocked(
            "Provider key metadata is missing required cap fields; AI is disabled.",
            "CAP_SCHEMA",
            "Check /api/v1/key using the safe diagnostic. A verified per-key limit, remaining allowance and reset policy are required.",
        )
    if any(
        data[k] is not None
        and (type(data[k]) not in (int, float) or not Decimal(str(data[k])).is_finite())
        for k in ("limit", "limit_remaining")
    ) or data["limit_reset"] not in (None, "daily", "weekly", "monthly"):
        raise Blocked(
            "Provider cap metadata has an unsupported format; AI is disabled.",
            "CAP_SCHEMA",
            "Check required numeric cap fields with the safe diagnostic. Do not share raw provider responses or bypass verification.",
        )
    if (
        type(data.get("usage")) not in (int, float)
        or not Decimal(str(data.get("usage"))).is_finite()
    ):
        data = {**data, "usage": None}
    return {
        k: data.get(k) for k in ("limit", "limit_remaining", "limit_reset", "usage")
    }


def key_limits(data=None):
    """Fail closed on every unknown/unlimited/resetting/exhausted provider cap."""
    data = read_key_metadata() if data is None else data
    if data.get("limit") is None:
        raise Blocked(
            "This OpenRouter key has no independent spending limit; AI is disabled.",
            "KEY_UNLIMITED",
            "In OpenRouter edit this key: set a positive credit limit no greater than JURY_SPEND_CAP_USD and set reset to Never. Save it, then retry status.",
        )
    if data.get("limit_reset") is not None:
        raise Blocked(
            "This OpenRouter key's spending limit resets; AI is disabled.",
            "KEY_RESETTING",
            "Set this key's OpenRouter limit reset to Never. Keep its total limit within the configured demo ceiling.",
        )
    try:
        maximum = Decimal(os.getenv("JURY_SPEND_CAP_USD", "0"))
        if not maximum.is_finite() or maximum <= 0:
            raise InvalidOperation
    except InvalidOperation as exc:
        raise Blocked(
            "The application's spending ceiling is invalid; AI is disabled.",
            "CONFIG_CAP_INVALID",
            "Set a positive finite JURY_SPEND_CAP_USD in Render, with JURY_DAILY_CAP_USD and OPENROUTER_MAX_RUN_COST_USD, then redeploy.",
        ) from exc
    for k in ("limit", "limit_remaining"):
        if (
            type(data.get(k)) not in (int, float)
            or not Decimal(str(data[k])).is_finite()
        ):
            raise Blocked(
                "Provider cap values have an unsupported format; AI is disabled.",
                "CAP_SCHEMA",
                "Use the safe operator diagnostic to check required numeric cap fields; do not bypass verification.",
            )
    limit, remaining = (
        Decimal(str(data["limit"])),
        Decimal(str(data["limit_remaining"])),
    )
    if limit <= 0 or remaining <= 0:
        raise Blocked(
            "This key's spending allowance is zero or exhausted; AI is disabled.",
            "KEY_EXHAUSTED",
            "Check the key's remaining limit and account credits in OpenRouter. Keep any replacement key within the approved independent ceiling.",
        )
    if limit > maximum:
        raise Blocked(
            "The provider key limit exceeds this demo's configured ceiling; AI is disabled.",
            "KEY_LIMIT_TOO_HIGH",
            "Lower this key's OpenRouter total limit to JURY_SPEND_CAP_USD or less, with reset Never. Do not raise the app ceiling just to enable the button.",
        )
    return data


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
