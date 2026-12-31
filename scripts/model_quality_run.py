"""Fixed target/extractor factorial with shared generations and durable study journals."""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import compiler, gate, provider, router, sources
from backend import config as cfg
from backend.models import Question
from scripts import benchmark_run as io
from scripts import benchmark_v3, independent
from scripts import comparison_run as shared
from scripts import model_quality_plan as design
from scripts.publish_scores import activate, enrich_delivery


def pair(m, target, extractor):
    return {
        "target": m["endpoints"][target],
        "extractor": m["endpoints"][extractor],
        "temperature": m["temperature"],
        "targetMaxTokens": m["targetMaxTokens"],
        "extractorMaxTokens": m["extractorMaxTokens"],
        "modelSelection": "explicit-frozen-study",
        "parentStudy": m["approval"],
    }


def execute(folder, m, approve, *, resume=False, stop_after=None):
    if not cfg.CLOUD or design.plan(folder) != m or approve != m["approval"]:
        raise ValueError(
            "Approve the exact fixed model-quality study; no substitutions"
        )
    for target in m["targetModels"]:
        for extractor in m["extractionModels"]:
            cap, _, _ = router.preflight(models=(target, extractor))
            if cap < Decimal(m["proposedCapUSD"]):
                raise ValueError("Server cap is below approved study cap")
    folder.mkdir(parents=True, exist_ok=resume)
    with io.exclusive(folder):
        path = folder / "manifest.json"
        if path.exists():
            if not resume or io.read(path) != m:
                raise ValueError("Existing study changed")
        else:
            io.atomic(path, m)
        (folder / "journal").mkdir(exist_ok=True)
        status = shared.checkpoint(folder)
        if status["uncertain"]:
            raise ValueError(
                "Uncertain calls must be reconciled; never retry automatically"
            )
        if len(status["completed"]) == len(shared.cases()):
            return status
        if provider.status()["status"] != "ready":
            raise ValueError("Provider preflight failed")
        sp = folder / "sources.json"
        rows = io.read(sp) if sp.exists() else sources.probes(True)
        if not sp.exists():
            io.atomic(sp, rows)
        if not sources.current(rows):
            raise ValueError("Shared approved evidence is not current")
        count = 0
        for c in shared.cases():
            if c["id"] in status["completed"]:
                continue
            jp = folder / "journal" / (c["id"] + ".json")
            doc = (
                io.read(jp)
                if jp.exists()
                else {
                    "caseId": c["id"],
                    "sourceObservationsHash": cfg.digest(rows),
                    "stages": {},
                    "complete": False,
                }
            )
            if doc["sourceObservationsHash"] != cfg.digest(rows):
                raise ValueError("Source observations changed")
            for ti, target in enumerate(m["targetModels"]):
                if not sources.current(rows):
                    raise ValueError("Shared observations expired")
                p = pair(m, target, m["extractionModels"][0])

                def generate(ledger, c=c):
                    return {
                        "answer": provider.generate(c["text"], c["context"], ledger)
                    }

                raw = shared.execute_stage(
                    folder,
                    jp,
                    doc,
                    "target-" + str(ti),
                    m,
                    p,
                    "question",
                    io.reserve(p["target"], 768),
                    generate,
                )
                for ei, extractor in enumerate(m["extractionModels"]):
                    key = f"gate-{ti}-{ei}"
                    if key in doc["stages"]:
                        continue
                    if raw["status"] != "DONE":
                        doc["stages"][key] = {
                            "status": "ERROR",
                            "calls": [],
                            "elapsedMs": 0,
                            "error": "Shared target unavailable; no substitute generation",
                        }
                        io.atomic(jp, doc)
                        continue
                    if not sources.current(rows):
                        raise ValueError("Shared observations expired")
                    p = pair(m, target, extractor)

                    def check(ledger, c=c, raw=raw, target=target):
                        d = gate.decide(
                            Question(
                                question=c["text"],
                                context=c["context"],
                                requestId="quality-" + c["id"],
                            ),
                            "live_model_quality",
                            raw=raw["answer"],
                            rows=rows,
                            recorded_incomplete=any(
                                x.get("finish") != "stop" for x in raw["calls"]
                            ),
                        )
                        d["model"] = target
                        return {"decision": d, "answer": d["answer"]}

                    shared.execute_stage(
                        folder,
                        jp,
                        doc,
                        key,
                        m,
                        p,
                        "control",
                        2 * io.reserve(p["extractor"], 256),
                        check,
                    )
            doc["complete"] = True
            io.atomic(jp, doc)
            status = shared.checkpoint(folder)
            count += 1
            if stop_after and count >= stop_after:
                break
        return status


def records(folder):
    m = io.read(folder / "manifest.json")
    if (
        m["approval"] != cfg.digest({k: v for k, v in m.items() if k != "approval"})
        or m["backendRevision"] != cfg.revision()
    ):
        raise ValueError("Restore frozen model-quality implementation")
    if m["scoringProtocol"] != independent.protocol.signature() or any(
        cfg.digest((cfg.ROOT / "scripts" / n).read_text(encoding="utf8")) != h
        for n, h in m["runnerHashes"].items()
    ):
        raise ValueError("Study or scoring code changed")
    if m["casesHash"] != cfg.digest(io.read(shared.DESIGN)["cases"]):
        raise ValueError("Design changed")
    status = shared.checkpoint(folder)
    if status["uncertain"] or len(status["completed"]) != len(shared.cases()):
        raise ValueError("Incomplete model-quality study")
    result = []
    for c in shared.cases():
        doc = io.read(folder / "journal" / (c["id"] + ".json"))
        if doc["sourceObservationsHash"] != cfg.digest(
            io.read(folder / "sources.json")
        ):
            raise ValueError("Shared evidence changed")
        for ti, target in enumerate(m["targetModels"]):
            raw = doc["stages"][f"target-{ti}"]
            for ei, extractor in enumerate(m["extractionModels"]):
                stage = doc["stages"][f"gate-{ti}-{ei}"]
                d = dict(stage.get("decision", {}))
                identity = {
                    "dataset": "model-quality-dev-v1",
                    "split": "dev",
                    "provider": "openrouter",
                    "targetModel": target,
                    "extractionModel": extractor,
                    "targetEndpoint": m["endpoints"][target]["route"],
                    "extractionEndpoint": m["endpoints"][extractor]["route"],
                    "providerURL": router.BASE,
                    "compilerVersion": compiler.VERSION,
                    "ruleVersion": sources.VERSION,
                    "appRevision": m["backendRevision"],
                    "registryHash": m["registryHash"],
                    "design": m["casesHash"],
                }
                d.update(
                    decisionId="Q-"
                    + cfg.digest([m["approval"], c["id"], target, extractor])[:32],
                    origin="live_model_quality",
                    original=raw.get("answer"),
                    answer=stage.get("answer", "No response available."),
                    question=c["text"],
                    context=d.get("context", c["context"]),
                    declaredContext=c["context"],
                    benchmark=c,
                    evaluation=identity,
                    ruleVersion=sources.VERSION,
                    calls=stage["calls"],
                    elapsedMs=stage["elapsedMs"] + raw["elapsedMs"],
                    gateOnlyMs=stage["elapsedMs"],
                    sharedGenerationMs=raw["elapsedMs"],
                    verdict="ERROR"
                    if stage["status"] == "ERROR"
                    else d.get("verdict", "ERROR"),
                )
                d.setdefault("findings", [])
                result.append(d)
    return result


def review(cmd, folder, out, paths=()):
    ds = records(folder)
    pack = independent.packet(ds, benchmark_v3.item)
    docs = [io.read(p) for p in paths]
    if cmd == "forms":
        out.mkdir(parents=True, exist_ok=False)
        for slot in "AB":
            independent.render(pack, slot, out / (slot + ".html"))
        # A separate blinded semantic sheet; predictions are deliberately omitted.
        spans = {}
        for d in ds:
            for s in d.get("compiled", {}).get("spans", []):
                row = {
                    "question": d["question"],
                    "context": d.get("declaredContext", d["context"]),
                    "span": s["span"],
                }
                spans[cfg.digest(row)] = {
                    **row,
                    "reviewA": None,
                    "reviewB": None,
                    "adjudicator": None,
                }
        io.atomic(
            out / "semantic-span-sheet.json",
            {
                "status": "PENDING_INDEPENDENT_SEMANTIC_REVIEW",
                "sources": pack["refs"],
                "items": spans,
                "note": "Annotate canonical meaning and any omitted material claim independently; model labels are not truth. No semantic-completeness score is available.",
            },
        )
    elif cmd == "disputes":
        if len(docs) != 2:
            raise ValueError("Supply real independent A and B files")
        _, diff = independent.resolve(pack, docs)
        if diff:
            independent.render(pack, "C", out, diff)
    else:
        result = independent.report(ds, pack, docs, benchmark_v3.item)
        enrich_delivery(result, ds, docs, benchmark_v3.item)
        usage = io.usage(shared.all_calls(folder), False)
        result.update(
            study="model-quality-dev-v1",
            usage=usage,
            actualProviderUSD=usage["reportedUSD"]
            if not usage["missingCostCalls"]
            else None,
            sharedGenerationUsage=io.usage(
                [c for c in shared.all_calls(folder) if c["role"] == "target"], False
            ),
            inferenceRecorded=True,
            usageAllocation="Overall usage includes shared target calls once. Group usage contains gate/extraction calls only; group end-to-end latency includes its shared generation.",
            semanticExtractionCompleteness="PENDING_INDEPENDENT_SPAN_REVIEW",
        )
        for g in result["groups"]:
            members = independent.cohort(ds, g["group"])
            g["structuredExtraction"] = {
                "acceptedOriginal": sum(
                    d.get("compiled", {}).get("extraction") == "validated"
                    for d in members
                ),
                "withOriginalText": sum(bool(d["original"]) for d in members),
                "unmappedSpans": sum(
                    not s["mapped"]
                    for d in members
                    for s in d.get("compiled", {}).get("spans", [])
                ),
                "scope": "Structural acceptance and deterministic coverage, not semantic correctness.",
            }
        with out.open("x", encoding="utf8") as f:
            json.dump(result, f, indent=2)
        return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["plan", "run", "forms", "disputes", "evaluate"])
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--approve")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--reviews", type=Path, nargs="*", default=[])
    p.add_argument("--activate", action="store_true")
    a = p.parse_args()
    if a.command == "plan":
        m = design.plan(a.folder)
        with a.out.open("x", encoding="utf8") as f:
            json.dump(m, f, indent=2)
        print(
            m["approval"],
            m["maximumCalls"],
            m["maximumEstimatedUSD"],
            m["proposedCapUSD"],
        )
    elif a.command == "run":
        print(execute(a.folder, io.read(a.out), a.approve, resume=a.resume))
    else:
        result = review(a.command, a.folder, a.out, a.reviews)
        if a.activate:
            if a.command != "evaluate":
                raise ValueError("Only validated scores may be activated")
            activate(result, cfg.ROOT / "data", filename="model-quality-scored-v1.json")
