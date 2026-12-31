"""Safe read-only operator diagnostic, also available in the minimal image."""

import json

from . import config, router


def diagnostic():
    result = {
        "provider": config.PROVIDER,
        "inferenceCalls": 0,
        "accountBalance": "Not returned by key metadata. Check the OpenRouter dashboard.",
    }
    try:
        data = router.read_key_metadata()
        result["keyBudget"] = data
        router.key_limits(data)
        result.update(code="CAP_VERIFIED", capVerified=True)
    except router.Blocked as exc:
        result.update(
            code=exc.code,
            capVerified=False,
            message=str(exc),
            operatorAction=exc.action,
        )
    return result


if __name__ == "__main__":
    print(json.dumps(diagnostic(), indent=2))
