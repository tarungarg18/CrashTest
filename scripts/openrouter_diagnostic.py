"""Read-only operator diagnostic. Never prints a key or makes inference requests."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx

from backend import config


def diagnostic():
    if not config.ROUTER_KEY:
        return {
            "checked": False,
            "reason": "No configured OpenRouter key in the selected provider environment.",
        }
    try:
        r = httpx.get(
            "https://openrouter.ai/api/v1/key",
            headers={"Authorization": "Bearer " + config.ROUTER_KEY},
            timeout=8,
            trust_env=False,
        )
        result = {"checked": True, "status": r.status_code, "inferenceCalls": 0}
        if r.status_code == 200:
            data = r.json()["data"]
            result["keyBudget"] = {
                k: data.get(k)
                for k in ("limit", "limit_remaining", "limit_reset", "usage")
            }
            result["accountBalance"] = (
                "Not returned by this endpoint. Check the OpenRouter dashboard."
            )
        else:
            result["message"] = (
                "Provider access or credit check unavailable. Check account credits and key permissions/budget in the dashboard."
            )
        return result
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return {
            "checked": False,
            "reason": "Provider metadata unavailable; no inference attempted.",
        }


if __name__ == "__main__":
    print(json.dumps(diagnostic(), indent=2))
