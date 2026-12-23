"""Two synthetic requests through the real ASGI service. No paid retries."""

import json
import sys
import uuid
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import router
from backend.api import app


def run(out, question):
    if not cfg.CLOUD:
        raise SystemExit("Enable OpenRouter explicitly")
    out.mkdir(parents=True, exist_ok=False)
    client = TestClient(app, headers={"X-Gate-Key": cfg.GATE_KEY})
    status = client.get("/api/status").json()
    print(status["status"])
    if status["status"] != "ready":
        raise SystemExit("Preflight failed")
    limit = min(Decimal(status["capUSD"]), Decimal("0.10"))
    spent = Decimal(0)
    for path, body in [
        ("assistant/respond", {"question": question}),
        ("controls", {"sample": "negative"}),
    ]:
        _cap, target, extractor = router.preflight()

        def bound(ep, n):
            return (
                Decimal(ep["inputUSD"]) * ep["context"] + Decimal(ep["outputUSD"]) * n
            )

        if (
            spent
            + bound(extractor, 256) * 2
            + (bound(target, 768) if "question" in body else 0)
            > limit
        ):
            raise SystemExit("Insufficient remaining budget")
        response = client.post(
            "/v1/" + path,
            json={
                **body,
                "requestId": uuid.uuid4().hex,
                "context": {"internet": "stable", "language": "English"},
            },
        )
        d = response.json()
        serialized = json.dumps(d, ensure_ascii=False, indent=2)
        if cfg.ROUTER_KEY in serialized:
            raise RuntimeError("Secret in response")
        (out / (d["decisionId"] + ".json")).write_text(serialized, encoding="utf8")
        for c in d["calls"]:
            spent += Decimal(
                str(c["costUSD"] if c.get("costUSD") is not None else c["reservedUSD"])
            )
        print(
            d["origin"],
            d["verdict"],
            [
                (c["role"], c.get("status"), c.get("finish"), c.get("actualProvider"))
                for c in d["calls"]
            ],
            spent,
            flush=True,
        )
        response.raise_for_status()
        if (
            not d["sourcesValid"]
            or not d["calls"]
            or any(c.get("finish") != "stop" for c in d["calls"])
            or d["compiled"]["unresolved"]
            and any("extraction" in s for s in d["compiled"]["unresolved"])
        ):
            raise SystemExit("Source or generation incomplete")
        if "sample" in body and d["verdict"] != "REPAIRED":
            raise SystemExit("Control failed")
        if not client.post("/cases/" + d["decisionId"] + "/replay", json={}).json()[
            "matches"
        ]:
            raise SystemExit("Replay mismatch")


if __name__ == "__main__":
    run(
        Path(sys.argv[1]),
        sys.argv[2]
        if len(sys.argv) > 2
        else "Must I pay a fee or upload proof for Udyam registration?",
    )
