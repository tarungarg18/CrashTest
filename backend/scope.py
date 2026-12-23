"""Conservative question coverage. Only narrowly recognized fact questions skip routing."""

import re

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
    q = " ".join(question.lower().split()).rstrip("?.")
    q = re.sub(
        r"^(?:i only have a mobile phone|i have limited internet|i am offline)\. ",
        "",
        q,
    )
    q = re.sub(r"\? (?:answer in one sentence|please keep it brief)$", "", q)
    q = q.replace("when registering on udyam", "for udyam registration")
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


def bind(plan, question, *, truncated=False):
    spec = scope(question)
    issues = list(plan["unresolved"])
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
        "truncated": bool(truncated or plan.get("truncated")),
        "unresolved": list(dict.fromkeys(issues)),
    }
