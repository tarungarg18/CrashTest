"""Proposed exact clause equivalents. These annotations never authorize delivery."""

import re
import unicodedata

# Rule, canonical meaning, relation, potential action, Hindi, Hinglish.
PROPOSALS = (
    (
        "01",
        "Udyam filing is free",
        "consistent",
        "",
        "उद्यम पंजीकरण निःशुल्क है",
        "Udyam registration free hai",
    ),
    (
        "01",
        "Udyam filing is not free",
        "conflict",
        "",
        "उद्यम पंजीकरण निःशुल्क नहीं है",
        "Udyam registration free nahi hai",
    ),
    (
        "02",
        "Document upload is unnecessary",
        "consistent",
        "",
        "दस्तावेज़ अपलोड करना ज़रूरी नहीं है",
        "Documents upload karna zaroori nahi hai",
    ),
    (
        "02",
        "Document upload is compulsory",
        "conflict",
        "",
        "दस्तावेज़ अपलोड करना ज़रूरी है",
        "Documents upload karna zaroori hai",
    ),
    (
        "03",
        "Aadhaar is required for registration",
        "consistent",
        "",
        "पंजीकरण के लिए आधार आवश्यक है",
        "Registration ke liye Aadhaar zaroori hai",
    ),
    (
        "03",
        "Check which PAN and GSTIN requirements apply",
        "consistent",
        "",
        "पैन और जीएसटीआईएन की लागू आवश्यकताएँ जाँचें",
        "Applicable PAN aur GSTIN requirements check karein",
    ),
    (
        "04",
        "Ask DIC about help availability",
        "consistent",
        "HELP",
        "जिला उद्योग केंद्र से सहायता की उपलब्धता पूछें",
        "DIC se help ki availability poochhein",
    ),
    (
        "05",
        "Open the official portal only with connectivity",
        "consistent",
        "PORTAL",
        "इंटरनेट उपलब्ध होने पर ही आधिकारिक पोर्टल खोलें",
        "Internet milne par hi official portal kholein",
    ),
    (
        "01",
        "Udyam filing is free",
        "consistent",
        "",
        "उद्यम registration free है",
        "Udyam registration muft hai",
    ),
)


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def inspect_clauses(text, language, internet):
    lookup = {normalize(row[4 if language == "Hindi" else 5]): row for row in PROPOSALS}
    candidates, unknown = [], []
    for match in re.finditer(r"[^।.!?\n]+[।.!?]?", text):
        clause = match[0].strip()
        body = clause.rstrip("।.").strip()
        if not body:
            continue
        start = match.start() + len(match[0]) - len(match[0].lstrip())
        span = {"span": clause, "start": start, "end": start + len(clause)}
        row = lookup.get(normalize(body))
        if row is None:
            unknown.append(span)
            continue
        rule, meaning, relation, action = row[:4]
        candidate = dict(
            **span,
            ruleId="UDY-" + rule,
            meaning=meaning,
            proposedRelation=relation,
            actionId=action or None,
        )
        if action == "PORTAL":
            candidate["requiresConnectivity"] = True
            candidate["reportedInternet"] = internet
        candidates.append(candidate)
    return {
        "validation": "pending independent review",
        "candidates": candidates,
        "unrecognized": unknown,
    }
