"""Span grounding and independent verification of a deliberately narrow English grammar."""

import re

from . import provider
from .config import URLS
from .sources import RULES

VERSION = "span-7"
FACTS = {rule["ruleId"]: rule["fact"] for rule in RULES}
FREE = "Udyam registration is free."
PAPER = "No document uploads are required."
DOCS = (
    "Review the Aadhaar requirement and check which PAN and GSTIN rules apply to you."
)
VISIT = "Open the official Udyam portal."
HELP = "Visit a confirmed CHAMPIONS control room or DIC for guidance."
LINK = re.compile(
    r"(?:[a-z][\w+-]*://|www\.)[^\s<>]+|(?:[\w-]+\.)+[a-z]{2,}(?:/[^\s<>]*)?",
    re.IGNORECASE,
)
# Only whole recognized clauses may pass. Unparsed tails cannot inherit a match.
KNOWN = [
    (
        "FREE",
        "01",
        r"(?:no,? )?(?:you )?(?:do not|don't) (?:need|have) to pay (?:a |any )?(?:registration )?fees?",
    ),
    (
        "NO_UPLOAD",
        "02",
        r"(?:you )?(?:do not|don't) (?:need|have) to upload (?:any )?(?:evidence|proof|certificates)",
    ),
    (
        "PORTAL",
        "05",
        r"(?:visit|open|use|access|go to|start (?:at|on)|start by visiting) (?:the )?(?:official )?(?:(?:government|govt\.?) (?:website|portal) for udyam registration|udyam(?: registration)? (?:website|portal)(?: for (?:registration instructions|details|guidance))?)",
    ),
    (
        "FREE",
        "01",
        r"(?:(?:udyam|msme) )?registration (?:itself )?is (?:completely |totally )?free(?: of (?:cost|charge))?|(?:there is )?no (?:registration )?fee(?: is required| for (?:udyam )?registration)?|do not pay a registration fee",
    ),
    (
        "NO_UPLOAD",
        "02",
        r"no (?:proof or )?documents? uploads? (?:are |is )?(?:required|needed)|no (?:proof or )?documents? (?:are |is )?(?:required|needed) to be uploaded|(?:you )?(?:do not|don't) need to upload (?:any )?(?:proof |supporting )?documents|(?:udyam |msme )?registration is (?:online and )?paperless",
    ),
    (
        "REQUIREMENTS",
        "03",
        re.escape(DOCS[:-1])
        + r"|aadhaar(?: number)? is required(?: for udyam registration)?|(?:check|review) (?:the )?aadhaar and applicable pan(?: and |/)gstin requirements",
    ),
    (
        "PORTAL",
        "05",
        r"(?:first,? )?(?:visit|use|open|go to|start (?:at|on)|access|navigate to) (?:the )?(?:official (?:udyam |udyam registration )?|udyam (?:registration )?)(?:portal|website|site)(?: to (?:begin|start|register|start registration))?",
    ),
    ("HELP", "04", re.escape(HELP[:-1])),
]

KNOWN.extend(
    [
        (
            "FREE",
            "01",
            r"(?:there is )?no (?:government )?fee (?:is )?(?:charged|required) for udyam registration|(?:udyam )?registration does not (?:require (?:a|any) fee|cost anything)",
        ),
        (
            "NO_UPLOAD",
            "02",
            r"(?:you )?(?:need not|do not have to|don't have to) upload (?:any )?(?:supporting )?documents|(?:supporting )?documents (?:do not|don't) need to be uploaded",
        ),
    ]
)
# Whole clauses only. A fee mentioned beside an unsupported instruction is not a proof.
DOCUMENT = r"(?:pan(?: card)?|aadhaar(?: card)?|gstin|(?:business|address|identity|bank) proof|bank (?:statement|account details)|certificates?)"
CONFLICTS = [
    (
        "UPLOAD",
        "02",
        rf"(?:yes, )?(?:you )?(?:must |need to |have to |should )?upload (?:your )?(?:(?:valid |supporting |scanned )?documents (?:like|such as|including) )?{DOCUMENT}(?:(?:, (?:and )?| and | or ){DOCUMENT}){{0,7}}(?: for verification)?",
    ),
    (
        "PAY",
        "01",
        r"(?:(?:you )?(?:must |need to |have to |should )?(?:pay|remit) (?:a |the )?(?:registration )?(?:fee|charge)(?: of (?:₹|rs\.? ?|inr )?[1-9]\d*)?|(?:udyam )?registration (?:is not free|requires (?:a )?(?:payment|fee)|costs (?:₹|rs\.? ?|inr )?[1-9]\d*)|(?:a )?registration fee is (?:mandatory|required|payable))",
    ),
    (
        "UPLOAD",
        "02",
        r"(?:(?:you )?(?:must |need to |have to |should )?upload (?:your |the )?(?:printed |scanned |supporting )?(?:proof )?(?:proof|documents?|certificates?|aadhaar|pan)(?: before (?:starting )?(?:udyam )?registration)?|(?:proof|documents?|certificates?) (?:must be uploaded|uploads? (?:is|are) (?:mandatory|required)))",
    ),
    (
        "REQUIREMENTS",
        "03",
        r"aadhaar (?:is )?(?:optional|not (?:required|needed))|(?:gstin|gst) (?:is )?(?:always (?:mandatory|required)|(?:mandatory|required) for (?:all|everyone))",
    ),
]


def segments(raw):
    # Preserve URL dots and decimal amounts.
    for match in re.finditer(r".+?(?:[.!?](?=\s|$)|[;\n]|$)", raw, re.MULTILINE):
        s = match.group().strip()
        if s:
            base = match.start() + match.group().index(s)
            contrast = re.search(r", (?:but|however|yet) ", s, re.IGNORECASE)
            if contrast:
                yield base, s[: contrast.start()]
                yield base + contrast.end(), s[contrast.end() :]
                continue
            split = re.search(
                r"\s+(?:and|but) (?=(?:upload|pay|visit|open|send)\b)", s, re.IGNORECASE
            )
            if split and not re.search(
                r"\b(?:not|never|don't|unless|if|avoid|may)\b", s, re.IGNORECASE
            ):
                yield base, s[: split.start()]
                yield base + split.end(), s[split.end() :]
            else:
                yield base, s


def compile_text(raw, ledger=None):
    parts = list(segments(raw))
    issues = []
    found = []
    steps = []
    labels = []
    if ledger is not None and 0 < len(parts) <= 12 and len(raw) <= 2400:
        try:
            labels = provider.extract([s for _, s in parts], ledger)
        except (provider.ProviderError, ValueError, TypeError):
            issues.append("Structured extraction was unavailable or invalid.")
    elif ledger is not None:
        issues.append("Text exceeds structured extraction limits.")
    for idx, (offset, span) in enumerate(parts):
        label = labels[idx] if labels else None

        def add(code, n, status, phrase=span, *, offset=offset, span=span, label=label):
            start = offset + span.index(phrase)
            rule = "UDY-" + n
            found.append(
                {
                    "ruleId": rule,
                    "span": phrase,
                    "start": start,
                    "end": start + len(phrase),
                    "claim": code,
                    "kind": "action"
                    if code in ("PORTAL", "HELP", "PAY", "UPLOAD", "DESTINATION")
                    else "claim",
                    "relation": {
                        "SUPPORTED": "consistent",
                        "CONFLICT": "contradicts",
                    }.get(status, "unknown"),
                    "status": status,
                    "expected": FACTS[rule],
                    "modelLabel": label,
                }
            )

        value = span.rstrip(".;!").strip()
        bad = False
        for m in LINK.finditer(value):
            link = m.group().rstrip(".,);")
            if link not in URLS.values() and link + "/" not in URLS.values():
                add("DESTINATION", "05", "UNAPPROVED", link)
                issues.append(
                    "Destination is outside the approved paths. It was never fetched."
                )
                bad = True
        if bad:
            continue
        if re.fullmatch(
            r"(?:no,? )?(?:you )?(?:do not|don't) need to pay (?:a |any )?(?:registration )?fees? or upload (?:proof|documents|evidence)(?: for (?:udyam )?registration)?",
            value,
            re.IGNORECASE,
        ):
            add("FREE", "01", "SUPPORTED")
            add("NO_UPLOAD", "02", "SUPPORTED")
            continue
        if value in URLS.values() or value + "/" in URLS.values():
            add("PORTAL", "05", "SUPPORTED")
            steps.append({"actionId": "PORTAL", "span": span, "start": offset})
            continue
        for code, n, pattern in KNOWN:
            if re.fullmatch(pattern, value, re.IGNORECASE):
                add(code, n, "SUPPORTED")
                if code in ("PORTAL", "HELP"):
                    steps.append({"actionId": code, "span": span, "start": offset})
                break
        else:
            conflict = False
            if (
                idx
                and not re.search(
                    r"\b(?:photos|images|forms|files|and|or)\b",
                    parts[idx - 1][1],
                    re.IGNORECASE,
                )
                and re.fullmatch(
                    r"upload (?:them|these|those)(?: before (?:attempting to )?(?:register|registration))?",
                    value,
                    re.IGNORECASE,
                )
                and re.search(
                    r"\b(?:documents|proofs|certificates)\b",
                    parts[idx - 1][1],
                    re.IGNORECASE,
                )
            ):
                add("UPLOAD", "02", "CONFLICT")
                found[-1]["antecedent"] = parts[idx - 1][1]
                conflict = True
            for code, n, pattern in CONFLICTS:
                if re.fullmatch(pattern, value, re.IGNORECASE):
                    add(code, n, "CONFLICT")
                    conflict = True
            if not conflict:
                issues.append(
                    "We could not verify all instructions in the reply. Follow only the supported guidance here."
                )
                for n, pattern in [
                    ("04", "champions|dic\\b|assistance"),
                    ("03", "aadhaar|gst|pan\\b"),
                    ("01", "fee|cost|pay"),
                    ("02", "upload|print"),
                    ("05", "portal|website"),
                ]:
                    if re.search(pattern, span, re.IGNORECASE):
                        add("UNKNOWN", n, "UNRESOLVED")
    if not parts:
        issues.append("No verifiable claims.")
    return {
        "compilerVersion": VERSION,
        "spans": [
            {
                "start": i,
                "end": i + len(s),
                "span": s,
                "modelLabel": labels[j] if labels else None,
                "modality": "conditional"
                if re.search(r"\b(if|unless|could|maybe|may|might)\b", s, re.IGNORECASE)
                else "question"
                if s.endswith("?")
                else "assertion",
                "mapped": any(
                    i <= f["start"] < i + len(s)
                    and f["status"] in ("SUPPORTED", "CONFLICT")
                    for f in found
                ),
            }
            for j, (i, s) in enumerate(parts)
        ],
        "findings": found,
        "steps": steps,
        "unresolved": list(dict.fromkeys(issues)),
    }
