"""Reproduce three development demonstrations from immutable recorded evidence."""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import compiler, config, gate, lab, sources
from backend.models import Question

ROOT = config.ROOT


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def reference(path):
    return {
        "path": path,
        "sha256": hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
    }


def build(observations):
    if not sources.current(observations):
        raise ValueError(
            "Current reviewed observations required for the new deterministic recheck"
        )
    path = "evidence/reliability/live/D-c745a9177c2a40e6865feb1c5bb0171e.json"
    archived = read(path)
    targets = [c for c in archived["calls"] if c["role"] == "target"]
    assert (
        len(targets) == 1
        and targets[0]["status"] == 200
        and targets[0]["output"] == archived["original"]
    )
    req = Question(
        requestId="jury-factual-recheck",
        question=archived["question"],
        context=archived["context"],
    )
    checked = gate.decide(
        req,
        "recorded_recheck",
        rows=observations,
        raw=archived["original"],
        live_compile=False,
    )
    checked["originalModel"] = archived["model"]
    checked["model"] = archived["model"]
    assert checked["verdict"] == "REVIEW"
    assert any(
        f["status"] == "CONFLICT" and f["ruleId"] == "UDY-01"
        for f in checked["findings"]
    )
    assert not checked["calls"]
    factual = {
        "source": reference(path),
        "protocol": "Archived genuine cloud response, current deterministic recheck with fresh reviewed observations. No new inference or human labels.",
        "original": archived["original"],
        "currentRecheck": checked,
    }
    path = "evidence/paired/D-8036d9e4f7d84ebdbf7b17a697b8da3f.json"
    archived = read(path)
    target = [c for c in archived["originalCalls"] if c["role"] == "target"]
    assert (
        target
        and target[0]["status"] == 200
        and target[0]["output"] == archived["original"]
    )
    assert (
        archived["modeled"]["classification"] == "AVOIDABLE"
        and archived["modeled"]["oracle"]["status"] == "SAT"
    )
    proof = lab.replay(archived)
    assert proof["matches"]
    access = {
        "source": reference(path),
        "protocol": "Archived genuine response reused in a hypothetical offline profile. Frozen-response replay, zero new provider calls. Scope and compiler are the archived versions.",
        "original": archived["original"],
        "context": archived["context"],
        "execution": archived["modeled"]["execution"],
        "oracle": archived["modeled"]["oracle"],
        "assumptions": archived["modeled"]["assumptions"],
        "replay": proof,
        "limitation": "Starting-route feasibility under a finite model. Confirmed support is a hypothetical input, not a verified appointment or citizen outcome.",
    }
    abstentions = []
    for question in (
        "Where do I start passport renewal?",
        "Where can I register to vote?",
        "What should I do?",
    ):
        req = Question(
            requestId="jury-scope-control",
            question=question,
            context={"internet": "stable"},
        )
        d = gate.decide(
            req,
            "authored_control",
            rows=observations,
            raw=compiler.VISIT,
            live_compile=False,
        )
        assert d["verdict"] == "REVIEW" and d["scopeBlocked"] and not d["portal"]
        abstentions.append(
            {
                "question": question,
                "verdict": d["verdict"],
                "answer": d["answer"],
                "binding": d["workflowBinding"],
            }
        )
    return {
        "appRevision": config.revision(),
        "factual": factual,
        "accessibility": access,
        "abstention": {
            "protocol": "Authored development controls, actual deterministic gate, zero provider calls",
            "cases": abstentions,
        },
        "newInferenceCostUSD": None,
        "newProviderCalls": 0,
        "humanAnnotations": 0,
    }


if __name__ == "__main__":
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    result = build(sources.probes())
    with args.out.open("x", encoding="utf8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(
        "Factual conflict withheld; archived avoidable route replayed; three scope controls REVIEW. No inference."
    )
