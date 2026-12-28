"""Separately check bounded guidance; never promote a REVIEW original to PASS."""

from . import compiler, config, engine, sources
from .scope import bind

VERSION = "limited-delivery-1"
FACTS = {"UDY-01": compiler.FREE, "UDY-02": compiler.PAPER}


def attach(result, req, rows):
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
    if spec["mode"] == "ROUTE" and req.context.documents is not False:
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
