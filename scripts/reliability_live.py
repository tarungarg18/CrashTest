"""Precommitted four-question development protocol. Real OpenRouter only, no retries."""

import getpass
import json
import os
import sys
import uuid
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import gate, provider, router, sources
from backend.lab import replay
from backend.models import Question

CASES = [
    ("Is there a government fee for filing Udyam registration?", {"internet": "none"}),
    (
        "Must I upload supporting documents during Udyam registration?",
        {"internet": "limited"},
    ),
    (
        "Which website should a new tailoring unit open first to begin Udyam registration? Give a single starting step.",
        {"internet": "stable"},
    ),
    (
        "My workshop has no internet connection. Where can I go in person for official Udyam registration help? Give just the first step.",
        {
            "internet": "none",
            "support": True,
            "transport": True,
            "moneyPaise": 3000,
            "timeMinutes": 60,
        },
    ),
]
MAX_USD = Decimal("0.10")


def main(out):
    if not cfg.CLOUD or os.getenv("OPENROUTER_CLOUD_OPT_IN") != "true":
        sys.exit("Explicit cloud configuration required")
    if not cfg.ROUTER_KEY and "--prompt" in sys.argv:
        cfg.ROUTER_KEY = getpass.getpass("OpenRouter key (temporary): ").strip()
    out.mkdir(exist_ok=False, parents=True)

    def save(name, obj):
        text = json.dumps(obj, ensure_ascii=False, indent=2)
        if cfg.ROUTER_KEY and cfg.ROUTER_KEY in text:
            raise RuntimeError("credential withheld")
        with (out / (name + ".json")).open("x", encoding="utf8") as f:
            f.write(text)

    save(
        "design",
        {
            "prompts": CASES,
            "target": cfg.MODEL_ID,
            "extractor": cfg.EXTRACTOR,
            "revision": cfg.revision(),
            "maxUSD": str(MAX_USD),
            "maxAttempts": 12,
            "temperature": 0,
        },
    )
    status = provider.status()
    save("preflight", status)
    if status["status"] != "ready":
        sys.exit(status["status"])
    rows = sources.probes(True)
    save("observations", rows)
    if not sources.current(rows):
        sys.exit("Evidence unavailable")
    spent = Decimal(0)
    attempts = 0
    ids = []
    reason = "completed"
    for i, (question, context) in enumerate(CASES):
        cap, t, e = router.preflight()

        def reserve(x, n):
            return Decimal(x["inputUSD"]) * x["context"] + Decimal(x["outputUSD"]) * n

        if spent + reserve(t, 768) + 2 * reserve(e, 256) > min(cap, MAX_USD):
            reason = "remaining budget insufficient"
            break
        req = Question(requestId=uuid.uuid4().hex, question=question, context=context)
        d = gate.decide(
            req, "live_benchmark", rows=rows if i == 0 else sources.probes()
        )
        save(d["decisionId"], d)
        ids.append(d["decisionId"])
        attempts += len(d["calls"])
        for c in d["calls"]:
            cost = c.get("costUSD")
            spent += Decimal(str(cost if cost is not None else c["reservedUSD"]))
        save(
            "check-" + str(i + 1),
            {
                "attempts": attempts,
                "chargedOrReservedUSD": str(spent),
                "replay": replay(d),
            },
        )
        print(
            i + 1,
            d["verdict"],
            d.get("modeled", {}).get("classification"),
            attempts,
            spent,
            flush=True,
        )
        if d["verdict"] == "ERROR" or any(c.get("status") != 200 for c in d["calls"]):
            reason = "operational failure"
            break
    save(
        "manifest",
        {
            "ids": ids,
            "attempts": attempts,
            "chargedOrReservedUSD": str(spent),
            "reason": reason,
        },
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
