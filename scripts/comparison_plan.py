"""Quote the separately declared development study. This command performs no inference."""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import config as cfg
from backend import router, sources
from scripts.benchmark_run import reserve


def plan():
    design = json.loads(
        (cfg.ROOT / "benchmarks/comparison-dev-v1/design.json").read_text()
    )
    target = {
        k: v
        for k, v in router.discover(design["target"]["model"]).items()
        if k != "checkedAt"
    }
    verifier = {
        k: v
        for k, v in router.discover(design["verifier"]["model"]).items()
        if k != "checkedAt"
    }
    n = len(design["cases"])
    upper = reserve(target, 768) * n + reserve(verifier, 256) * 4 * n
    base = {
        "study": design["version"],
        "designHash": cfg.digest(design),
        "protocolHash": cfg.digest(
            (cfg.ROOT / "docs/COMPARISON-DEV-v1.md").read_text()
        ),
        "backendRevision": cfg.revision(),
        "registryHash": cfg.digest(sources.REGISTRY),
        "target": target,
        "verifier": verifier,
        "normalCalls": 4 * n,
        "maximumCalls": 5 * n,
        "maximumEstimatedUSD": str(upper),
        "proposedCapUSD": design["proposedCapUSD"],
        "withinCap": upper <= Decimal(design["proposedCapUSD"]),
        "status": "PENDING_SEPARATE_APPROVAL",
        "inferenceExecuted": False,
    }
    return {**base, "configurationFingerprint": cfg.digest(base)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    a = p.parse_args()
    result = plan()
    with a.out.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    print(
        result["configurationFingerprint"],
        result["maximumEstimatedUSD"],
        result["maximumCalls"],
    )
