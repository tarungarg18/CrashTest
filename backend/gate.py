"""One delivery gate for the consumer, external integrations and lab."""

import time
import uuid

from . import compiler as cmp
from . import config as cfg
from . import engine, provider, sources
from .languages import localize
from .models import CONTROLS


def assess(plan, context, modeled):
    unknowns = plan["unresolved"].copy()
    if context.language != "English":
        unknowns.append("Only English wording has been reviewed.")
    if modeled["classification"] != "SUCCESS":
        if context.internet == "unknown":
            unknowns.append("Internet access is unconfirmed.")
        if context.internet == "none":
            unknowns.append("The online starting point needs connectivity.")
        if plan["steps"]:
            unknowns.append("The proposed preparation route is blocked or unconfirmed.")
    if context.timeMinutes == 0:
        unknowns.append("No preparation time is available.")
    if context.documents is False:
        unknowns.append(
            "Check access to applicable identity and tax details before starting."
        )
    if (
        any(s["actionId"] == "HELP" for s in plan["steps"])
        and context.support is not True
    ):
        unknowns.append("Local assistance is unconfirmed.")
    return list(dict.fromkeys(unknowns))


def checklist(ctx):
    steps = [cmp.DOCS, cmp.FREE + " " + cmp.PAPER]
    if ctx.internet in ("limited", "none", "unknown"):
        steps.append(
            "Save this checklist offline. Confirm internet access before opening the portal."
        )
    if ctx.internet not in ("none", "unknown"):
        steps.append(cmp.VISIT)
    else:
        steps.append("Open the official portal only when a connection is available.")
    steps.append(
        "If you need help, check CHAMPIONS or DIC availability first. Local costs and waits are unknown."
    )
    return steps


def decide(
    req, origin, *, rows=None, raw=None, visible=None, compiled=None, live_compile=True
):
    start = time.monotonic()
    ledger = []
    result = {
        "schemaVersion": 1,
        "decisionId": "D-" + uuid.uuid4().hex,
        "origin": origin,
        "at": cfg.now(),
        "workflowId": req.workflowId,
        "ruleVersion": sources.VERSION,
        "appRevision": cfg.revision(),
        "model": cfg.MODEL_ID if hasattr(req, "question") else None,
        "question": getattr(req, "question", None),
        "goal": req.goal,
        "requestedSourceVersion": req.sourceVersion,
        "context": req.context.model_dump(),
        "calls": ledger,
        "original": None,
        "revised": None,
        "findings": [],
        "unknowns": [],
        "linkChecks": [],
        "evidence": [],
        "checklist": [],
        "answer": "",
        "verdict": "ERROR",
        "portal": cfg.PORTAL,
    }
    try:
        if raw is None:
            if hasattr(req, "question"):
                raw = provider.generate(
                    req.question,
                    visible if visible is not None else result["context"],
                    ledger,
                )
            elif hasattr(req, "sample"):
                raw = CONTROLS[req.sample]
            else:
                raw = req.advice
        result["original"] = raw
        rows = sources.probes() if rows is None else rows
        result.update(linkChecks=rows, evidence=sources.evidence(rows))
        valid = sources.current(rows) and req.sourceVersion in (None, sources.VERSION)
        plan = compiled or cmp.compile_text(raw, ledger if live_compile else None)
        modeled = engine.analyze(result["context"], plan, valid)
        result.update(
            compiled=plan,
            findings=plan["findings"],
            modeled=modeled,
            sourcesValid=valid,
        )
        unknown = assess(plan, req.context, modeled)
        if not valid:
            unknown.append(
                "Required official evidence is missing, changed, stale or unavailable. Check the official portal directly."
            )
        truncated = bool(
            ledger
            and ledger[0]["role"] == "target"
            and ledger[0].get("finish") != "stop"
        )
        if truncated:
            unknown.append("Model response was truncated.")
            modeled.update(classification="INCONCLUSIVE", signature=None)
        conflict = (
            any(f["status"] == "CONFLICT" for f in plan["findings"])
            or modeled["classification"] == "AVOIDABLE"
        )
        result["originalUnknowns"] = unknown.copy()
        if (
            valid
            and conflict
            and not truncated
            and not plan["unresolved"]
            and req.context.language == "English"
        ):
            result["repairScope"] = cfg.digest(
                [result["context"], sources.VERSION, rows, raw]
            )
            route = (
                cmp.HELP
                if modeled["oracle"].get("witness") == ["HELP"]
                and req.context.internet in ("none", "unknown")
                else cmp.VISIT
            )
            revision = f"{cmp.FREE} {cmp.PAPER} {cmp.DOCS} {route}"
            check = cmp.compile_text(revision, ledger if live_compile else None)
            checked = engine.analyze(result["context"], check, valid)
            result.update(revised=revision, recheck=check, recheckedModel=checked)
            remaining = assess(check, req.context, checked)
            if (
                not remaining
                and sources.current(rows)
                and not any(f["status"] != "SUPPORTED" for f in check["findings"])
                and len(check["findings"]) == 4
            ):
                result.update(verdict="REPAIRED", answer=revision)
                unknown = []
            else:
                unknown.extend(
                    remaining or ["Revision did not pass independent checks."]
                )
        elif (
            not unknown
            and plan["findings"]
            and all(f["status"] == "SUPPORTED" for f in plan["findings"])
        ):
            result.update(verdict="PASS", answer=raw)
        if not result["answer"]:
            result.update(
                verdict="REVIEW",
                answer=(
                    cmp.FREE + " " + cmp.PAPER + " " + cmp.DOCS
                    if valid
                    else "Open the official portal to review current requirements. We could not verify the procedure."
                ),
            )
        result.update(
            unknowns=list(dict.fromkeys(unknown)),
            checklist=checklist(req.context)
            if valid
            else ["Check the current official instructions before acting."],
        )
        localize(result)
    except provider.ProviderError as exc:
        result.update(
            unknowns=[str(exc)],
            answer="The assistant could not respond. No unchecked advice was delivered.",
        )
    result["elapsedMs"] = round((time.monotonic() - start) * 1000)
    result["providerMs"] = sum(c["elapsedMs"] for c in ledger)
    result["verificationMs"] = result["elapsedMs"] - result["providerMs"]
    return result
