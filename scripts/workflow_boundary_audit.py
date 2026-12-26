"""Development-only domain relevance controls. Run as a module from the repository root."""

import json

from backend import compiler, config, gate, sources
from backend.models import Question


def probe():
    rows = [
        dict(snapshot, observedAt=config.now(), state="current", mode="fixture")
        for snapshot in sources.REGISTRY["snapshots"].values()
    ]
    observations = []
    for question, expected in (
        ("Where do I start Udyam registration?", "PASS"),
        ("Where do I start passport renewal?", "REVIEW"),
        ("Where can I register to vote?", "REVIEW"),
    ):
        request = Question(
            requestId="workflow-boundary-dev",
            question=question,
            context={"internet": "stable"},
        )
        decision = gate.decide(
            request,
            "authored_control",
            rows=rows,
            raw=compiler.VISIT,
            live_compile=False,
        )
        observations.append(
            {
                "question": question,
                "expectedByAuthor": expected,
                "actual": decision["verdict"],
                "scope": decision["verificationScope"],
                "execution": decision["modeled"]["classification"],
                "providerCalls": len(decision["calls"]),
            }
        )
    return {
        "origin": "authored_control",
        "sourceMode": "fixture",
        "appRevision": config.revision(),
        "raw": compiler.VISIT,
        "observations": observations,
    }


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
