"""Execution and accounting shared by the v3 CLI. No inference on import or plan."""

import json
import os
import sys
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from backend import compiler, gate, provider, router, sources
from backend import config as cfg
from backend.models import Advice, Question
from scripts import independent_config as protocol


def atomic(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


@contextmanager
def exclusive(folder):
    # OS releases the lock even on process death. Never delete another owner's lock.
    with (folder / ".run.lock").open("a+b") as f:
        f.seek(0)
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def endpoint(model):
    if cfg.CLOUD:
        return {k: v for k, v in router.discover(model).items() if k != "checkedAt"}
    url = urlsplit(cfg.MODEL_URL)
    if (
        url.scheme not in ("http", "https")
        or url.hostname not in ("127.0.0.1", "localhost", "::1")
        or url.username
        or url.password
        or url.query
        or url.fragment
    ):
        raise ValueError(
            "Local benchmark requires a loopback model URL without credentials or query"
        )
    return {
        "model": model,
        "route": cfg.MODEL_URL,
        "provider": "local",
        "context": None,
        "inputUSD": "0",
        "outputUSD": "0",
    }


def reserve(ep, tokens):
    return (
        Decimal(ep["inputUSD"]) * (ep["context"] or 0)
        + Decimal(ep["outputUSD"]) * tokens
    )


def plan(cases, dataset, seal, split, out, cap):
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Duplicate case IDs")
    if not cap.is_finite() or cap < 0:
        raise ValueError("Invalid aggregate cap")
    if cfg.CLOUD and not all(
        os.getenv(k) for k in ("OPENROUTER_TARGET_MODEL", "OPENROUTER_EXTRACTOR_MODEL")
    ):
        raise ValueError("Explicit target and extractor IDs required")
    target = endpoint(cfg.MODEL_ID)
    extractor = endpoint(cfg.EXTRACTOR)
    identity = {
        "dataset": dataset,
        "split": split,
        "provider": cfg.PROVIDER,
        "targetModel": cfg.MODEL_ID,
        "extractionModel": cfg.EXTRACTOR,
        "targetEndpoint": target["route"],
        "extractionEndpoint": extractor["route"],
        "providerURL": router.BASE if cfg.CLOUD else cfg.MODEL_URL,
        "compilerVersion": compiler.VERSION,
        "ruleVersion": sources.VERSION,
        "appRevision": cfg.revision(),
        "registryHash": cfg.digest(sources.REGISTRY),
        "design": seal,
    }
    count = len(cases)
    questions = sum(c["kind"] == "question" for c in cases)
    nt = 768 if cfg.CLOUD else 170
    price = reserve(target, nt) * questions + reserve(extractor, 256) * 2 * count
    estimate = {
        "questions": questions,
        "controls": count - questions,
        "normalCalls": questions + count,
        "maxCalls": questions + 2 * count,
        "maxUSD": str(price),
        "capUSD": str(cap),
        "withinCap": price <= cap,
    }
    # Check all schemas before any request. Do not print any held text.
    for c in cases:
        request(c)
    manifest = {
        "schema": 2,
        "identity": identity,
        "estimate": estimate,
        "target": target,
        "extractor": extractor,
        "temperature": 0,
        "targetMaxTokens": nt,
        "extractorMaxTokens": 256,
        "caseIds": [c["id"] for c in cases],
        "caseHashes": {c["id"]: cfg.digest(c) for c in cases},
        "selectionHash": cfg.digest(cases),
        "destinationHash": cfg.digest(str(out.resolve())),
        "protocol": protocol.signature(),
        "runnerRevision": cfg.digest(
            [
                Path(__file__).read_text(encoding="utf8"),
                Path(__file__).with_name("benchmark_v3.py").read_text(encoding="utf8"),
            ]
        ),
    }
    return {**manifest, "approval": cfg.digest(manifest)}


def request(c):
    params = {"context": c["context"], "requestId": "bench-" + cfg.digest(c)[:32]}
    if c["kind"] == "control":
        return Advice(advice=c["text"], **params)
    if c["kind"] == "question":
        return Question(question=c["text"], **params)
    raise ValueError("Unknown case kind")


def usage(calls, local):
    reported = Decimal(0)
    reserved = Decimal(0)
    missing = 0
    tokens = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    measured = 0
    for call in calls:
        u = call.get("usage") or {}
        if all(type(u.get(k)) is int and u[k] >= 0 for k in tokens):
            measured += 1
            for k in tokens:
                tokens[k] += u[k]
        if call.get("costUSD") is None:
            missing += 1
            if not local:
                reserved += Decimal(call["reservedUSD"])
        else:
            cost = Decimal(str(call["costUSD"]))
            if not cost.is_finite() or cost < 0:
                raise ValueError("Invalid reported cost")
            reported += cost
    return {
        "attempts": len(calls),
        "tokens": tokens,
        "callsWithTokenUsage": measured,
        "reportedUSD": str(reported) if missing < len(calls) else None,
        "missingCostCalls": missing,
        "unpricedReservationUSD": str(reserved),
        "chargedOrReservedUSD": str(reported + reserved),
    }


def validate(manifest, d):
    identity = manifest["identity"]
    c = d["benchmark"]
    if manifest["caseHashes"].get(c["id"]) != cfg.digest(c):
        raise ValueError("Changed case")
    if (
        d.get("declaredContext", d["context"]) != request(c).context.model_dump()
        or (d["question"] if c["kind"] == "question" else d["original"]) != c["text"]
    ):
        raise ValueError("Mismatched case inputs")
    if (
        d["evaluation"] != identity
        or d["appRevision"] != identity["appRevision"]
        or d["ruleVersion"] != identity["ruleVersion"]
    ):
        raise ValueError("Mixed benchmark provenance")
    if d["origin"] != (
        "authored_control" if c["kind"] == "control" else "live_benchmark"
    ):
        raise ValueError("Origin mismatch")
    for call in d["calls"]:
        ep = manifest["target" if call["role"] == "target" else "extractor"]
        if (
            call["request"]["model"] != ep["model"]
            or call["adapter"] != identity["provider"]
        ):
            raise ValueError("Unexpected model or adapter")
        if (
            call.get("status") == 200
            and call.get("output")
            and (
                call.get("model") != ep["model"]
                or (
                    identity["provider"] == "openrouter"
                    and call.get("actualProvider") != ep["provider"]
                )
            )
        ):
            raise ValueError("Response identity mismatch")


def records(out, m):
    by_id = {}
    for p in sorted(out.glob("D-*.json")):
        d = read(p)
        key = d["benchmark"]["id"]
        if key in by_id or key not in m["caseIds"] or p.stem != d["decisionId"]:
            raise ValueError("Duplicate or unexpected decision")
        validate(m, d)
        by_id[key] = d
    return by_id


def execute(cases, out, m, approve, resume, stop_after=None, frozen=None):
    estimate = m["estimate"]
    cloud = cfg.CLOUD
    if not estimate["withinCap"]:
        raise ValueError("Worst case exceeds approved aggregate cap")
    if (cloud or m["identity"]["split"] == "held" or len(cases) > 6) and approve != m[
        "approval"
    ]:
        raise ValueError("Explicit matching --approve fingerprint required")
    if m["identity"]["split"] in ("held", "all") and (
        frozen is None or read(frozen) != m
    ):
        raise ValueError("Held execution requires the exact approved --frozen manifest")
    if stop_after is not None and stop_after < 1:
        raise ValueError("Invalid checkpoint interval")
    if cloud:
        server_cap, _, _ = router.preflight()
        if Decimal(estimate["capUSD"]) > server_cap:
            raise ValueError("Approved cap exceeds server cap")
    if not resume:
        out.mkdir(parents=True, exist_ok=False)
    with exclusive(out):
        mf = out / "manifest.json"
        if resume:
            if read(mf) != m:
                raise ValueError("Plan changed. Resume refused.")
        else:
            atomic(mf, m)
        journal = out / "journal"
        journal.mkdir(exist_ok=True)
        done = records(out, m)
        active = {p.stem for p in journal.glob("*.json")}
        prior = out / "checkpoint.json"
        if prior.exists():
            old = read(prior)
            if (
                not set(old["completed"]) <= set(done)
                or not set(old["uncertain"]) <= active
            ):
                raise ValueError("Missing committed evidence")
        if not set(done) <= active or not active <= set(m["caseIds"]):
            raise ValueError("Checkpoint mismatch")

        def checkpoint():
            uncertain = sorted(active - set(done))
            logs = [call for d in done.values() for call in d["calls"]]
            for key in uncertain:
                logs.extend(read(journal / (key + ".json"))["calls"])
            totals = usage(logs, not cloud)
            state = {
                "completed": {k: v["decisionId"] for k, v in done.items()},
                "uncertain": uncertain,
                "remaining": len(cases) - len(active),
                "errors": [k for k, d in done.items() if d["verdict"] == "ERROR"],
                "usage": totals,
            }
            atomic(out / "checkpoint.json", state)
            if Decimal(totals["chargedOrReservedUSD"]) > Decimal(estimate["capUSD"]):
                raise ValueError("Reported spend above cap")
            return state

        state = checkpoint()
        if not state["remaining"]:
            return state
        status = provider.status()
        if status["status"] != "ready":
            raise ValueError("Provider preflight failed: " + status["status"])
        rows = sources.probes(True)
        if not sources.current(rows):
            raise ValueError("Official evidence unavailable")
        count = 0
        for c in cases:
            key = c["id"]
            if key in active:
                continue
            # Quarantine interrupted cases. In-flight calls still consume their reservations.
            remaining = Decimal(estimate["capUSD"]) - Decimal(
                state["usage"]["chargedOrReservedUSD"]
            )
            bound = 2 * reserve(m["extractor"], 256)
            if c["kind"] == "question":
                bound += reserve(m["target"], m["targetMaxTokens"])
            if bound > remaining:
                raise ValueError("Insufficient aggregate budget")
            if not sources.current(rows):
                raise ValueError("Evidence expired")
            req = request(c)
            path = journal / (key + ".json")

            def persist(log, path=path, key=key):
                atomic(path, {"caseId": key, "calls": log})

            persist([])
            active.add(key)
            token = provider.benchmark_policy.set((m, persist, c["kind"]))
            try:
                d = gate.decide(
                    req,
                    "authored_control" if c["kind"] == "control" else "live_benchmark",
                    rows=rows if not count else [dict(r, mode="cached") for r in rows],
                )
            finally:
                provider.benchmark_policy.reset(token)
            d.update(benchmark=c, evaluation=m["identity"])
            atomic(out / (d["decisionId"] + ".json"), d)
            validate(m, d)
            done[key] = d
            state = checkpoint()
            count += 1
            if (
                d["verdict"] == "ERROR"
                or any(
                    call.get("status") != 200 or not call.get("output")
                    for call in d["calls"]
                )
                or d.get("compiled", {}).get("extraction") == "unavailable"
                or d.get("recheck", {}).get("extraction") == "unavailable"
            ):
                raise ValueError(
                    "Provider or extraction failure preserved. Resume skips completed cases."
                )
            if stop_after and count >= stop_after:
                break
        return state
