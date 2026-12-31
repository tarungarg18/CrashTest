"""Observed pipeline signals, never a human correctness judgment."""

VERSION = "delivery-taxonomy-1"


def classify(d):
    plan = d.get("compiled", {})
    modeled = d.get("modeled", {})
    reasons = set(modeled.get("reasonCodes", []))
    codes = []

    def add(code, condition):
        if condition:
            codes.append(code)

    add(
        "UNSUPPORTED_QUESTION_SCOPE",
        d.get("scopeBlocked")
        or not plan.get("workflowBinding", {"accepted": True})["accepted"],
    )
    add(
        "SOURCE_LINKED_CONFLICT",
        any(f["status"] == "CONFLICT" for f in d.get("findings", [])),
    )
    add("UNRECOGNIZED_WORDING", any(not s.get("mapped") for s in plan.get("spans", [])))
    add(
        "INCOMPLETE_QUESTION_COVERAGE",
        "MISSING_FACT" in reasons
        or "WRONG_CHANNEL" in reasons
        or any("No verified starting action" in x for x in plan.get("unresolved", [])),
    )
    add("EXTRACTION_ERROR", plan.get("extraction") == "unavailable")
    add("UNRESOLVED_ADDITIONAL_CONTENT", bool(plan.get("unresolved")))
    add("SOURCE_UNAVAILABLE_OR_CHANGED", d.get("sourcesValid") is False)
    add(
        "ROUTE_FEASIBILITY_UNRESOLVED",
        d.get("verificationScope", {}).get("mode") in ("ROUTE", "MIXED", "ADVICE")
        and modeled.get("classification") not in ("SUCCESS", "NOT_APPLICABLE"),
    )
    add(
        "CORRECTION_NOT_DELIVERED",
        bool(d.get("revised")) and d["verdict"] != "REPAIRED",
    )
    add(
        "LANGUAGE_VALIDATION_PENDING", d.get("context", {}).get("language") != "English"
    )
    add("TRUNCATED_TARGET", plan.get("truncated"))
    for call in d.get("calls", []):
        code = call.get("errorCode")
        add(
            "PROVIDER_CONNECTION_ERROR",
            code in ("TRANSPORT_CONNECTION", "TRANSPORT_TIMEOUT")
            or call.get("status") not in (None, 200),
        )
        add("ADAPTER_REJECTION", bool(code and code.startswith("OUTPUT_")))
        add("INVALID_STRUCTURED_OUTPUT", code == "STRUCTURED_INCOMPLETE")
    add("INVALID_STRUCTURED_OUTPUT", plan.get("extractionFailure") == "INVALID_MAPPING")
    # Historical records may predate precise error codes. Keep their ambiguity explicit.
    add(
        "HISTORICAL_OPERATIONAL_ERROR_UNSPECIFIED",
        d.get("verdict") == "ERROR"
        and not any(c.get("errorCode") for c in d.get("calls", [])),
    )
    return {
        "version": VERSION,
        "codes": list(dict.fromkeys(codes)),
        "judgment": "Observed signals only; correctness and unrecognized paraphrase validity require independent review.",
    }
