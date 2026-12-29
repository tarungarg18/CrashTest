"""Public metadata and a fixed development factorial design. No inference."""

import argparse
import json
import sys
from decimal import ROUND_CEILING, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import router, sources
from scripts import benchmark_run as io

TARGETS = ("qwen/qwen3-32b", "qwen/qwen3-235b-a22b-2507")
EXTRACTORS = (
    "mistralai/mistral-small-3.1-24b-instruct",
    "meta-llama/llama-3.3-70b-instruct",
)


def plan(out=None):
    base = io.read(cfg.ROOT / "benchmarks/comparison-dev-v1/design.json")
    endpoints = {
        m: {k: v for k, v in router.discover(m).items() if k != "checkedAt"}
        for m in (*TARGETS, *EXTRACTORS)
    }
    n = len(base["cases"])
    # Generate each target once per question, then reuse its exact text for both extractors.
    upper = n * sum((io.reserve(endpoints[m], 768) for m in TARGETS), Decimal(0))
    upper += (
        n
        * len(TARGETS)
        * 2
        * sum((io.reserve(endpoints[m], 256) for m in EXTRACTORS), Decimal(0))
    )
    m = {
        "study": "model-quality-dev-v1",
        "split": "development",
        "cases": base["cases"],
        "casesHash": cfg.digest(base["cases"]),
        "targetModels": list(TARGETS),
        "extractionModels": list(EXTRACTORS),
        "endpoints": endpoints,
        "temperature": 0,
        "targetMaxTokens": 768,
        "extractorMaxTokens": 256,
        "targetCalls": n * len(TARGETS),
        "normalCalls": n * len(TARGETS) * (1 + len(EXTRACTORS)),
        "maximumCalls": n * len(TARGETS) * (1 + 2 * len(EXTRACTORS)),
        "maximumEstimatedUSD": str(upper),
        "proposedCapUSD": str(upper.quantize(Decimal("0.01"), rounding=ROUND_CEILING)),
        "backendRevision": cfg.revision(),
        "registryHash": cfg.digest(sources.REGISTRY),
        "protocolHash": cfg.digest(
            (cfg.ROOT / "docs/MODEL-QUALITY-DEV-v1.md").read_text(encoding="utf8")
        ),
        "status": "PENDING_SEPARATE_APPROVAL",
        "inferenceExecuted": False,
        "runtimeConstraints": {
            "fallbacks": False,
            "dataCollection": "deny",
            "zdr": True,
            "requireParameters": True,
        },
        "catalogLimitation": "Advertised support and route availability are not authenticated inference or ZDR success guarantees.",
        "destinationHash": cfg.digest(
            str((out or cfg.ROOT / "data/model-quality-dev-v1").resolve())
        ),
        "runnerHashes": {
            name: cfg.digest((cfg.ROOT / "scripts" / name).read_text(encoding="utf8"))
            for name in (
                "model_quality_run.py",
                "model_quality_plan.py",
                "comparison_run.py",
                "independent.py",
                "publish_scores.py",
            )
        },
        "scoringProtocol": __import__(
            "scripts.independent_config", fromlist=["signature"]
        ).signature(),
    }
    return {**m, "approval": cfg.digest(m)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    a = p.parse_args()
    m = plan()
    with a.out.open("x", encoding="utf8") as f:
        json.dump(m, f, indent=2)
    print(
        m["approval"], m["maximumCalls"], m["maximumEstimatedUSD"], m["proposedCapUSD"]
    )
