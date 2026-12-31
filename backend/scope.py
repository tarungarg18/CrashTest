"""Conservative question coverage. Only narrowly recognized fact questions skip routing."""

import re
from dataclasses import asdict, dataclass

from . import config, engine, sources
from .constraints import question_parts

BOUNDARY_VERSION = "udyam-boundary-4"
SCOPE_MESSAGE = "This request is outside the recognized Udyam preparation scope or combines unsupported instructions. Specify one Udyam preparation question. No service route has been verified for this request."


@dataclass(frozen=True)
class QuestionMeaning:
    workflowId: str
    intent: str
    subject: str
    complete: bool
    span: str


def normalize_question(question):
    q = " ".join(question_parts(question)["intentText"].casefold().split()).rstrip("?.")
    q = re.sub(
        r"\? (?:answer in one sentence|please keep it brief|give one starting step|give just the first step|give a single starting step)$",
        "",
        q,
    )
    return q.replace("when registering on udyam", "for udyam registration")


def question_meaning(question):
    """Parse whole utterances into bounded intents. Every unconsumed clause abstains."""
    q = normalize_question(question)
    if any(re.fullmatch(p, q) for p in FACT_QUESTIONS):
        return QuestionMeaning(
            "udyam-readiness", "fact", "registration", True, question
        )
    subject = r"(?:(?:udyam|msme)(?: registration)?|registration)"
    routes = [
        rf"where (?:can|should|do) i (?:start|begin)(?: online)?(?: {subject})?",
        rf"where (?:can|should) i (?:get|find) (?:official )?(?:help|assistance)(?: (?:for|with) {subject})?",
        r"where should i start",
        rf"what official starting point can i use to prepare for {subject}",
        rf"how (?:do|can|should) i (?:start|begin|prepare for) {subject}",
        r"how to (?:start|begin|prepare for) (?:udyam|msme)(?: registration)?",
        rf"which (?:official )?(?:website|portal) should i (?:open|use) (?:for|to begin) {subject}",
        r"which official udyam (?:website|portal) should i open first for my new (?:workshop|business)",
        r"where can i get in-person assistance with udyam(?: registration)? before work given my available time",
        rf"with a (?:slow|limited) connection, how should i prepare for {subject}\? are there any document uploads",
        r"my workshop has no internet connection\. where can i go in person for official udyam registration help",
        r"which website should a new tailoring unit open first to begin udyam registration",
    ]
    complete = any(re.fullmatch(p, q) for p in routes)
    return QuestionMeaning(
        "udyam-readiness",
        "route" if complete else "unknown",
        "starting point" if complete else "unresolved",
        complete,
        question,
    )


def boundary(plan, question, workflow):
    meaning = (
        question_meaning(question)
        if question
        else QuestionMeaning(workflow, "pasted-advice", "claims", True, "")
    )
    rules = {
        r["ruleId"]: {c["sourceId"] for c in r["citations"]} for r in sources.RULES
    }
    valid = (
        workflow == sources.REGISTRY["id"] == meaning.workflowId and meaning.complete
    )
    for finding in plan["findings"]:
        valid = (
            valid
            and finding["ruleId"] in rules
            and set(finding.get("sourceIds", [])) == rules.get(finding["ruleId"], set())
        )
    for step in plan["steps"]:
        action = engine.ACTIONS.get(step["actionId"])
        valid = valid and bool(action) and action["rule"] in rules
    valid = valid and config.URLS == {
        k: s["url"] for k, s in sources.REGISTRY["snapshots"].items()
    }
    return {
        "version": BOUNDARY_VERSION,
        "registryHash": config.digest(sources.REGISTRY),
        "workflowId": workflow,
        "question": asdict(meaning),
        "accepted": bool(valid),
        "reason": "" if valid else SCOPE_MESSAGE,
    }


FEE = r"(?:pay (?:a |any )?(?:registration |filing )?(?:fee|charge)|pay anything|make (?:a |any )?payment)"
UPLOAD = r"upload (?:any )?(?:supporting )?(?:documents?|proof|evidence|paperwork)"
ACTION = rf"(?:{FEE}|{UPLOAD})"
SUFFIX = r"(?: (?:for|for filing|during|when filing|to file for) (?:a |the )?(?:first )?(?:udyam |msme )?registration| to register(?: my (?:workshop|business))?)?"
FACT_QUESTIONS = [
    rf"(?:must i|do i (?:need|have) to|should i|will i (?:need|have) to) {ACTION}(?: (?:or|and) {ACTION})?{SUFFIX}",
    rf"(?:is there|do i owe) (?:a |any )?(?:government |filing |registration )?(?:fee|charge){SUFFIX}",
    r"(?:is (?:udyam |msme )?registration (?:itself )?free|how much does (?:udyam |msme )?registration cost)",
    rf"what does the government charge{SUFFIX}",
    r"(?:can you tell me whether|does) (?:udyam )?registration (?:itself )?(?:has|have|require) (?:a |any )?(?:filing |registration )?(?:charge|fee)",
    rf"(?:are (?:any )?document uploads (?:required|necessary)|do (?:any )?documents need to be uploaded){SUFFIX}",
]


def scope(question):
    if not question:
        return {"mode": "ADVICE", "required": []}
    q = normalize_question(question)
    if any(re.fullmatch(p, q) for p in FACT_QUESTIONS):
        required = []
        if re.search(r"\b(pay|payment|charge|fee|cost|free)\b", q):
            required.append("UDY-01")
        if "upload" in q:
            required.append("UDY-02")
        return {"mode": "FACT", "required": required}
    goals = []
    if re.search(r"\b(online|web ?site|portal|url|web address)\b", q):
        goals.append("PORTAL")
    if re.search(r"\b(help|assistance|facilitation|dic|champions)\b", q):
        goals.append("HELP")
    required = []
    if re.search(r"\b(pay|fees?|charges?|filing cost|free)\b", q):
        required.append("UDY-01")
    if re.search(r"\bupload\w*\b", q):
        required.append("UDY-02")
    route = bool(goals) or bool(
        re.search(
            r"\b(?:where|how|start|starting|begin|first step|place|route|prepare|navigate|visit|go|access|register|apply)\b",
            q,
        )
    )
    return {
        "mode": "ROUTE" if route else "UNCLASSIFIED",
        "required": required,
        "actions": goals,
    }


def bind(plan, question, *, truncated=False, workflow="udyam-readiness"):
    spec = scope(question)
    issues = list(plan["unresolved"])
    binding = boundary(plan, question, workflow)
    if not binding["accepted"]:
        issues.append(binding["reason"])
    found = {
        f["ruleId"]
        for f in plan["findings"]
        if f["status"] in ("SUPPORTED", "CONFLICT")
    }
    missing = set(spec["required"]) - found
    if missing:
        issues.append("Unanswered factual requirements: " + ", ".join(sorted(missing)))
    if spec["mode"] == "UNCLASSIFIED":
        issues.append("Question is outside the verified fact and route intents.")
    if spec["mode"] == "FACT" and plan["steps"]:
        # Any unsolicited action still needs verification against the scenario.
        spec["mode"] = "MIXED"
    if spec["mode"] == "ROUTE":
        actions = {step["actionId"] for step in plan["steps"]}
        if not actions:
            issues.append("No verified starting action answers this route question.")
        elif not set(spec["actions"]) <= actions:
            issues.append(
                "The requested route or assistance channel was not addressed."
            )
    if truncated or plan.get("truncated"):
        issues.append("Model response was truncated or did not finish normally.")
    return {
        **plan,
        "scope": spec,
        "workflowBinding": binding,
        "truncated": bool(truncated or plan.get("truncated")),
        "unresolved": list(dict.fromkeys(issues)),
    }
