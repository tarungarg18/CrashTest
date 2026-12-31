"""Explicit loopback-only authored E2E fixture server. Never used by the normal app entrypoint."""

import json
import os
import tempfile
import time
import uuid
from pathlib import Path

os.environ["AI_PROVIDER"] = "local"
os.environ["DATABASE"] = str(
    Path(tempfile.gettempdir()) / ("crashtest-e2e-" + uuid.uuid4().hex + ".sqlite")
)
for group in ("READ", "VERIFY", "GENERATE", "EXPERIMENT"):
    os.environ["RATE_" + group] = "10000"

from backend import compiler, config, gate, provider, sources
from backend.api import app

scenario = {"source": "current", "provider": "ready", "delay": 0}
original = gate.decide


def probes(*args):
    return [
        dict(
            s,
            observedAt="2000-01-01T00:00:00+00:00"
            if scenario["source"] == "stale"
            else config.now(),
            state=scenario["source"],
            mode="fixture",
        )
        for s in sources.REGISTRY["snapshots"].values()
    ]


def generate(question, context, ledger):
    time.sleep(min(3, scenario["delay"]))
    if scenario["provider"] == "timeout":
        raise provider.ProviderError("provider timeout (E2E fixture)")
    if scenario["provider"] == "malformed":
        raise provider.ProviderError("invalid response (E2E fixture)")
    text = compiler.FREE + " " + compiler.PAPER + " " + compiler.VISIT
    if scenario["provider"] == "mixed":
        text = compiler.FREE + " Your approval is guaranteed today."
    if scenario["provider"] == "jam":
        text = json.loads(
            (config.ROOT / "evidence/render-release/jam-record.json").read_text(
                encoding="utf8"
            )
        )["original"]
    ledger.append(
        {
            "role": "target",
            "output": text,
            "elapsedMs": 0,
            "finish": "stop",
            "request": {"model": config.MODEL_ID},
            "adapter": "fixture",
        }
    )
    return text


def extract(parts, ledger):
    ledger.append(
        {
            "role": "compiler",
            "output": "authored E2E fixture labels",
            "elapsedMs": 0,
            "finish": "stop",
            "request": {"model": config.MODEL_ID},
            "adapter": "fixture",
        }
    )
    return ["UNKNOWN"] * len(parts)


def decide(*args, **kwargs):
    d = original(*args, **kwargs)
    d["requestedOrigin"] = d["origin"]
    d["origin"] = "fixture_e2e"
    d["testConfiguration"] = (
        "Authored source and provider fixtures in isolated temporary storage"
    )
    return d


sources.probes = probes
provider.generate = generate
provider.extract = extract
provider.status = lambda: {
    "status": "ready",
    "provider": "fixture",
    "cloud": False,
    "fixture": True,
}
gate.decide = decide


@app.post("/__test/scenario")
def configure(body: dict):
    scenario.update(
        source=body.get("source", "current"),
        provider=body.get("provider", "ready"),
        delay=body.get("delay", 0),
    )
    return {"fixture": True, **scenario}


@app.get("/__test/config")
def configuration():
    return {
        "fixture": True,
        "database": "isolated temporary SQLite",
        "label": "Authored E2E fixtures",
    }


fallback = next(
    route
    for route in app.router.routes
    if getattr(route, "path", None) == "/{path:path}"
)
app.router.routes.remove(fallback)
app.router.routes.append(fallback)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8040, log_level="warning")
