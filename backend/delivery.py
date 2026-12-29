"""Separately check bounded guidance; never promote a REVIEW original to PASS."""

from . import compiler, config, engine, sources
from .scope import bind, question_meaning, scope

VERSION = "limited-delivery-2"
FACTS = {"UDY-01": compiler.FREE, "UDY-02": compiler.PAPER}


def _assess(result, req, rows):
    original = result.setdefault(
        "originalVerdict", "ERROR" if result["verdict"] == "ERROR" else "REVIEW"
    )
    result["delivery"] = {
        "version": VERSION,
        "status": "WITHHELD",
        "completeQuestion": False,
        "originalVerdict": original,
        "statements": [],
        "unresolved": list(result["unknowns"]),
        "reason": "No separately verified guidance is available.",
    }
    delivery = result["delivery"]
    if result.get("sourcesValid") and not sources.current(rows):
        result.update(
            verdict="REVIEW",
            sourcesValid=False,
            answer="Official evidence expired before delivery. Check current instructions before acting.",
            checklist=[],
        )
        result["unknowns"].append("Official evidence expired before delivery.")
        delivery["unresolved"] = list(result["unknowns"])
    if result.get("scopeBlocked") or not result.get("sourcesValid"):
        return
    if req.context.language != "English":
        delivery["reason"] = (
            "Independent native-language validation is pending. Draft companion text is not verified delivery."
        )
        return
    if result["verdict"] in ("PASS", "REPAIRED"):
        delivery.update(
            status="COMPLETE",
            completeQuestion=True,
            text=result["answer"],
            reason="All scoped checks passed; this is not a real-world success guarantee.",
            check=result.get("recheck", result.get("compiled")),
        )
        return
    question = getattr(req, "question", None)
    plan = result.get("compiled", {})
    if not question:
        result.update(
            answer="The external reply remains unverified. A recognized Udyam question is needed to provide separately checked, relevant limited guidance.",
            checklist=[],
        )
        delivery["reason"] = (
            "No question was supplied to establish relevance for partial delivery."
        )
        return
    if not plan.get("workflowBinding", {}).get("accepted"):
        return
    spec = plan["scope"]
    candidates = [text for rule, text in FACTS.items() if rule in spec["required"]]
    if (
        spec["mode"] == "ROUTE"
        and req.context.documents is not False
        and not result.get("constraintReconciliation", {}).get("routeUnresolved")
    ):
        witness = result["modeled"]["oracle"].get("witness")
        if witness in (["PORTAL"], ["HELP"]):
            candidates.append(
                compiler.VISIT if witness == ["PORTAL"] else compiler.HELP
            )
    refs = {r["ruleId"] for r in result["evidence"]}
    for text in candidates:
        # A unit has its own scope; whole-question omissions remain on the original.
        unit = bind(compiler.compile_text(text), None, workflow=req.workflowId)
        if (
            unit["unresolved"]
            or not unit["findings"]
            or any(
                f["status"] != "SUPPORTED" or f["ruleId"] not in refs
                for f in unit["findings"]
            )
        ):
            continue
        modeled = engine.analyze(result["context"], unit, True)
        if unit["steps"] and modeled["classification"] != "SUCCESS":
            continue
        rules = {f["ruleId"] for f in unit["findings"]}
        delivery["statements"].append(
            {
                "text": text,
                "check": unit,
                "modeled": modeled if unit["steps"] else None,
                "evidence": [r for r in result["evidence"] if r["ruleId"] in rules],
                "sourceObservations": [
                    {
                        k: r.get(k)
                        for k in (
                            "sourceId",
                            "sha256",
                            "sectionHash",
                            "observedAt",
                            "state",
                            "mode",
                        )
                    }
                    for r in rows
                ],
            }
        )
    if not sources.current(rows):
        delivery["statements"] = []
        delivery["reason"] = "Official evidence expired during the separate check."
        result.update(
            sourcesValid=False,
            verdict="REVIEW",
            answer=delivery["reason"],
            checklist=[],
        )
        result["unknowns"].append(delivery["reason"])
        delivery["unresolved"] = list(result["unknowns"])
        return
    if delivery["statements"]:
        text = " ".join(s["text"] for s in delivery["statements"])
        covered = {
            f["ruleId"] for s in delivery["statements"] for f in s["check"]["findings"]
        }
        delivery.update(
            status="PARTIAL",
            text=text,
            reason="Only these statements were checked separately. The complete original reply and question remain unresolved.",
            remainingRequirements=sorted(set(spec["required"]) - covered),
        )
        result["answer"] = (
            text + " This is limited guidance; the complete reply remains unverified."
        )
        result["checklist"] = [s["text"] for s in delivery["statements"]]
    else:
        result["answer"] = (
            "We could not verify guidance that answers this question under the stated constraints. Check the unresolved points before acting."
        )
        result["checklist"] = []
    delivery["contextHash"] = config.digest(result["context"])


def attach(result, req, rows):
    _assess(result, req, rows)
    delivery = result["delivery"]
    if result.get("sourcesValid") and not sources.current(rows):
        result.update(sourcesValid=False, verdict="REVIEW")
        delivery.update(
            status="WITHHELD",
            completeQuestion=False,
            statements=[],
            reason="Official evidence expired before delivery.",
        )
        result["unknowns"] = list(
            dict.fromkeys(result["unknowns"] + [delivery["reason"]])
        )
    current = bool(result.get("sourcesValid"))
    known = (
        result.get("workflowId") == sources.REGISTRY["id"]
        and not result.get("scopeBlocked")
        and (
            not result.get("question") or question_meaning(result["question"]).complete
        )
    )
    withheld = delivery["status"] == "WITHHELD"
    if withheld:
        result["checklist"] = []
        if result.get("scopeBlocked"):
            delivery["reason"] = "This request is outside the approved workflow scope."
        elif result["verdict"] == "ERROR":
            delivery["reason"] = (
                "The provider could not complete the request. No checked guidance was delivered."
            )
        elif not current:
            delivery["reason"] = (
                "Current official evidence could not be verified. No checked actionable guidance is available."
            )
            result["answer"] = delivery["reason"]
        else:
            result["answer"] = delivery["reason"]
        if result.get("translationStatus") and not result.get("scopeBlocked"):
            result["draftCompanion"] = {
                "status": "UNVERIFIED",
                "text": result["answer"],
                "canonical": result.get("canonicalAnswer"),
            }
            result["canonicalAnswer"] = delivery["reason"]
            from .languages import DRAFTS

            result["answer"] = DRAFTS[result["context"]["language"]][0]
    check = delivery.get("check", {})
    proof = (
        result.get("recheckedModel")
        if result["verdict"] == "REPAIRED"
        else result.get("modeled", {})
    )
    verified_portal = (
        delivery["status"] == "COMPLETE"
        and proof
        and proof.get("classification") == "SUCCESS"
        and any(s["actionId"] == "PORTAL" for s in check.get("steps", []))
    )
    verified_portal = verified_portal or any(
        s["modeled"]
        and s["modeled"]["classification"] == "SUCCESS"
        and any(a["actionId"] == "PORTAL" for a in s["check"]["steps"])
        for s in delivery["statements"]
    )
    resources = result.get("constraintReconciliation", {})
    requested = scope(result.get("question"))["mode"] in ("ROUTE", "ADVICE")
    connected = result["context"]["internet"] in ("stable", "limited")
    recommended = bool(
        known
        and current
        and verified_portal
        and connected
        and requested
        and not resources.get("routeUnresolved")
    )
    reason = (
        "A portal step was verified under the reconciled profile."
        if recommended
        else "Reference only; this is not a verified next step."
    )
    if not connected:
        reason += " Internet access must be available before opening it."
    if resources.get("requiresClarification"):
        reason += " Clarify the conflicting or unmodeled resource information first."
    if not current:
        reason += " Current source integrity or availability is unverified."
    portal = {
        "kind": "RECOMMENDED"
        if recommended
        else "CONDITIONAL_REFERENCE"
        if known
        else "HIDDEN",
        "url": config.PORTAL if known else None,
        "reason": reason,
        "evidenceCurrent": current,
        "actionAvailable": recommended,
        "internet": result["context"]["internet"],
    }
    if not known:
        result["portal"] = None
    if delivery["status"] == "COMPLETE":
        # Only checked answer spans become preparation items; no legacy template extras.
        result["checklist"] = list(
            dict.fromkeys(
                s["span"]
                for s in check.get("spans", [])
                if s.get("mapped")
                and (
                    recommended
                    or not any(
                        s["start"] <= a["start"] < s["end"]
                        and a["actionId"] == "PORTAL"
                        for a in check.get("steps", [])
                    )
                )
            )
        )
    saveable = delivery["status"] in ("PARTIAL", "COMPLETE")
    result["actionPolicy"] = {
        "version": "citizen-actions-1",
        "portal": portal,
        "saveGuidance": saveable,
        "saveKind": "GUIDANCE" if saveable else "REVIEW_SUMMARY",
        "offline": not connected,
    }
    heading = (
        "Checked complete guidance"
        if delivery["status"] == "COMPLETE"
        else "Separately checked limited guidance. The complete original reply remains unverified."
        if saveable
        else "Review summary — no checked actionable guidance"
    )
    lines = [
        heading,
        result["answer"],
        "Original verdict: " + result["originalVerdict"],
        "Whole-reply verdict: " + result["verdict"],
        *result["unknowns"],
        *["[ ] " + s for s in result["checklist"]],
    ]
    if portal["url"]:
        lines.extend(
            [
                "Verified recommended action"
                if recommended
                else "Conditional official reference",
                portal["reason"],
                portal["url"],
            ]
        )
    lines.extend(
        [
            result["decisionId"],
            "Independent preparation guidance only; no government submission or completion guarantee.",
        ]
    )
    result["exportText"] = "\n".join(lines)
    delivery["unresolved"] = list(result["unknowns"])
