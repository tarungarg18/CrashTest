"""Bounded user-resource statements, separate from question intent and model claims."""

import re

VERSION = "resource-reconciliation-1"
PRELUDES = {
    "i am offline": ("internet", "none"),
    "i have no internet": ("internet", "none"),
    "i have no internet connection": ("internet", "none"),
    "i have limited internet": ("internet", "limited"),
    "i have stable internet": ("internet", "stable"),
    "i have a stable internet connection": ("internet", "stable"),
    "i might be offline": ("internet", "unknown"),
    "i only have a mobile phone": ("device", "mobile_only"),
}


def question_parts(question):
    original = question or ""
    offset = 0
    observations = []
    while match := re.match(r"\s*([^.!?]+)[.!?](?:\s+|$)", original[offset:]):
        phrase = match[1].strip()
        key = " ".join(phrase.casefold().split())
        if key not in PRELUDES:
            break
        resource, value = PRELUDES[key]
        start = offset + match.start(1) + len(match[1]) - len(match[1].lstrip())
        observations.append(
            {
                "resource": resource,
                "value": value,
                "start": start,
                "end": start + len(phrase),
                "span": phrase,
                "source": "question",
            }
        )
        offset += match.end()
    # These existing accepted intent constructions retain their entire wording.
    for pattern, value in [
        (r"my workshop has no internet connection(?=\.)", "none"),
        (r"with a (?:slow|limited) connection(?=,)", "limited"),
    ]:
        match = re.match(pattern, original[offset:], re.IGNORECASE)
        if match:
            observations.append(
                {
                    "resource": "internet",
                    "value": value,
                    "start": offset,
                    "end": offset + match.end(),
                    "span": match[0],
                    "source": "question",
                }
            )
    return {
        "original": original,
        "intentText": original[offset:],
        "statements": observations,
    }


def reconcile(question, context):
    parsed = question_parts(question)
    declared = context.model_dump()
    effective = declared.copy()
    network = [s for s in parsed["statements"] if s["resource"] == "internet"]
    values = {s["value"] for s in network}
    conflicts = []
    notes = []
    if network:
        known = values - {"unknown"}
        selected = declared["internet"]
        if (
            len(known) > 1
            or (selected != "unknown" and any(v != selected for v in known))
            or "unknown" in values
        ):
            conflicts.append(
                {
                    "resource": "internet",
                    "structured": selected,
                    "questionValues": sorted(values),
                    "reason": "Connectivity statements disagree or remain uncertain. Clarify the profile before following a route.",
                }
            )
        # Never infer usable connectivity over an explicit offline statement.
        effective["internet"] = (
            "none"
            if "none" in values
            else "unknown"
            if "unknown" in values
            else "limited"
            if "limited" in values
            else "stable"
        )
    if any(s["resource"] == "device" for s in parsed["statements"]):
        notes.append(
            "Mobile-only access was stated. Device compatibility is not modeled or independently verified."
        )
    route_issues = [c["reason"] for c in conflicts] + notes
    report = {
        "version": VERSION,
        "originalQuestion": question,
        "normalizedIntent": parsed["intentText"],
        "declaredFields": sorted(context.model_fields_set),
        "declared": declared,
        "effective": effective,
        "statements": parsed["statements"],
        "conflicts": conflicts,
        "unmodeled": notes,
        "routeUnresolved": route_issues,
        "requiresClarification": bool(route_issues),
    }
    return context.model_copy(update={"internet": effective["internet"]}), report
