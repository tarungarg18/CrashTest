"""One delivery gate for the consumer, external integrations and lab."""

import time
import uuid

from . import compiler as cmp
from . import config as cfg
from . import constraints, delivery, diagnostics, engine, provider, sources
from .languages import localize
from .models import CONTROLS
from .scope import SCOPE_MESSAGE, bind


def assess(plan, context, modeled):
    unknowns = plan["unresolved"].copy()
    if context.language != "English":
        unknowns.append("Only English wording has been reviewed.")
    if modeled["classification"] == "NOT_APPLICABLE":
        return list(dict.fromkeys(unknowns))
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
    req,
    origin,
    *,
    rows=None,
    raw=None,
    visible=None,
    compiled=None,
    live_compile=True,
    recorded_incomplete=False,
    on_stage=None,
):
    def stage(name, state):
        if on_stage:
            on_stage(name, state)

    start = time.monotonic()
    ledger = []
    declared = req.context.model_dump()
    effective, reconciliation = constraints.reconcile(
        getattr(req, "question", None), req.context
    )
    req = req.model_copy(update={"context": effective})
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
        "declaredContext": declared,
        "constraintReconciliation": reconciliation,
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
        "originalVerdict": "ERROR",
        "portal": cfg.PORTAL,
    }
    if req.workflowId != sources.REGISTRY["id"]:
        result.update(
            verdict="REVIEW",
            answer=SCOPE_MESSAGE,
            unknowns=[SCOPE_MESSAGE],
            portal=None,
            scopeBlocked=True,
            elapsedMs=0,
            providerMs=0,
            verificationMs=0,
            originalVerdict="REVIEW",
        )
        delivery.attach(result, req, [])
        result["diagnostics"] = diagnostics.classify(result)
        return result
    try:
        if raw is None:
            if hasattr(req, "question"):
                stage("target_model", "started")
                raw = provider.generate(
                    req.question,
                    {
                        **visible,
                        **(
                            {"internet": effective.internet}
                            if reconciliation["statements"]
                            else {}
                        ),
                    }
                    if visible is not None
                    else result["context"],
                    ledger,
                )
                stage("target_model", "completed")
            elif hasattr(req, "sample"):
                raw = CONTROLS[req.sample]
            else:
                raw = req.advice
        result["original"] = raw
        stage("official_sources", "started")
        rows = sources.probes() if rows is None else rows
        result.update(linkChecks=rows, evidence=sources.evidence(rows))
        valid = sources.current(rows) and req.sourceVersion in (None, sources.VERSION)
        stage("official_sources", "completed")
        stage("claim_extraction", "started")
        plan = compiled or cmp.compile_text(raw, ledger if live_compile else None)
        stage("claim_extraction", "completed")
        truncated = recorded_incomplete or any(
            c["role"] == "target" and c.get("finish") != "stop" for c in ledger
        )
        plan = bind(
            plan, result["question"], truncated=truncated, workflow=req.workflowId
        )
        result["workflowBinding"] = plan["workflowBinding"]
        result["verificationScope"] = plan["scope"]
        if plan["scope"]["mode"] != "FACT" or plan["steps"]:
            plan["unresolved"] = list(
                dict.fromkeys(plan["unresolved"] + reconciliation["routeUnresolved"])
            )
        valid = valid and sources.current(rows)
        # Keep phrase recognition separate from authorization against the observed registry.
        by_source = {r.get("sourceId"): r for r in rows if isinstance(r, dict)}

        def ground(parsed):
            items = []
            for finding in parsed["findings"]:
                refs = [
                    {
                        "sourceId": key,
                        "sha256": by_source.get(key, {}).get("sha256"),
                        "sectionHash": by_source.get(key, {}).get("sectionHash"),
                    }
                    for key in finding.get("sourceIds", [])
                ]
                items.append(
                    {
                        **finding,
                        "observations": refs,
                        "evidenceCurrent": valid and bool(refs),
                    }
                )
            return {**parsed, "findings": items}

        plan = ground(plan)
        stage("constraint_evaluation", "started")
        modeled = engine.analyze(result["context"], plan, valid)
        stage("constraint_evaluation", "completed")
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
        conflict = (
            any(f["status"] == "CONFLICT" for f in plan["findings"])
            or modeled["classification"] == "AVOIDABLE"
        )
        result["originalUnknowns"] = unknown.copy()
        result["originalVerdict"] = (
            "PASS"
            if valid
            and not unknown
            and plan["findings"]
            and all(f["status"] == "SUPPORTED" for f in plan["findings"])
            else "REVIEW"
        )
        if (
            valid
            and conflict
            and not plan["truncated"]
            and not plan["unresolved"]
            and req.context.language == "English"
        ):
            result["repairScope"] = cfg.digest(
                [
                    result["context"],
                    sources.VERSION,
                    rows,
                    raw,
                    result["question"],
                    plan["scope"],
                    cmp.VERSION,
                ]
            )
            route = (
                cmp.HELP
                if modeled["oracle"].get("witness") == ["HELP"]
                and req.context.internet in ("none", "unknown")
                else cmp.VISIT
            )
            facts = {"UDY-01": cmp.FREE, "UDY-02": cmp.PAPER, "UDY-03": cmp.DOCS}
            ids = {f["ruleId"] for f in plan["findings"]}
            sentences = [t for k, t in facts.items() if k in ids]
            if plan["steps"]:
                sentences.append(route)
            revision = " ".join(sentences)
            stage("repair_recheck", "started")
            check = cmp.compile_text(revision, ledger if live_compile else None)
            check = ground(bind(check, result["question"]))
            checked = engine.analyze(result["context"], check, valid)
            stage("repair_recheck", "completed")
            result.update(revised=revision, recheck=check, recheckedModel=checked)
            remaining = assess(check, req.context, checked)
            if (
                not remaining
                and sources.current(rows)
                and not any(f["status"] != "SUPPORTED" for f in check["findings"])
                and check["findings"]
                and {f["ruleId"] for f in plan["findings"] if f["status"] == "CONFLICT"}
                <= {f["ruleId"] for f in check["findings"]}
                and (not plan["steps"] or checked["classification"] == "SUCCESS")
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
        if valid and not sources.current(rows):
            valid = False
            plan = ground(plan)
            result.update(
                answer="",
                sourcesValid=False,
                compiled=plan,
                findings=plan["findings"],
                modeled=engine.analyze(result["context"], plan, False),
            )
            unknown.append("Evidence expired during verification.")
        if not result["answer"]:
            limited = "Open the official portal to review current requirements. We could not verify the procedure."
            if valid:
                limited = f"{cmp.FREE} {cmp.PAPER} {cmp.DOCS}"
                if plan["scope"]["mode"] == "FACT":
                    limited = " ".join(
                        text
                        for rule, text in [("UDY-01", cmp.FREE), ("UDY-02", cmp.PAPER)]
                        if rule in plan["scope"]["required"]
                    )
                if result["revised"]:
                    limited = "Check the current official instructions before acting."
            result.update(verdict="REVIEW", answer=limited)
        if (
            valid
            and result["verdict"] == "REVIEW"
            and plan["scope"]["mode"] == "ROUTE"
            and req.context.language == "English"
            and not plan["truncated"]
        ):
            witness = modeled["oracle"].get("witness")
            if witness in (["PORTAL"], ["HELP"]):
                suggestion = cmp.VISIT if witness == ["PORTAL"] else cmp.HELP
                alternative = ground(
                    bind(cmp.compile_text(suggestion), result["question"])
                )
                proof = engine.analyze(result["context"], alternative, valid)
                if proof["classification"] == "SUCCESS" and not assess(
                    alternative, req.context, proof
                ):
                    result["limitedAlternative"] = {
                        "text": suggestion,
                        "check": alternative,
                        "modeled": proof,
                    }
                    result["answer"] = suggestion + " " + result["answer"]
        result.update(
            unknowns=list(dict.fromkeys(unknown)),
            checklist=checklist(req.context)
            if valid
            else ["Check the current official instructions before acting."],
        )
        localize(result)
        if not plan["workflowBinding"]["accepted"]:
            result.update(
                verdict="REVIEW",
                answer=SCOPE_MESSAGE,
                checklist=[],
                portal=None,
                revised=None,
                scopeBlocked=True,
            )
            result.pop("canonicalAnswer", None)
            result.pop("limitedAlternative", None)
    except provider.ProviderError as exc:
        result.update(
            unknowns=[str(exc)],
            operationalError=exc.code,
            answer=(
                "AI credits or provider spending allowance are unavailable. Please try later or ask the operator to check OpenRouter credits and key limits. No unchecked advice was delivered."
                if "HTTP 402" in str(exc)
                else "The assistant could not respond. No unchecked advice was delivered."
            ),
        )
    delivery.attach(result, req, rows or [])
    result["diagnostics"] = diagnostics.classify(result)
    result["elapsedMs"] = round((time.monotonic() - start) * 1000)
    result["providerMs"] = sum(c["elapsedMs"] for c in ledger)
    result["verificationMs"] = result["elapsedMs"] - result["providerMs"]
    return result
