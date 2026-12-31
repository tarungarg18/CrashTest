"""Span grounding and independent verification of a deliberately narrow English grammar."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict

from . import provider
from .config import URLS
from .sources import RULES
from .sources import VERSION as RULE_VERSION

VERSION = "span-11"


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    claim: Literal[
        "FREE",
        "PAY",
        "NO_UPLOAD",
        "UPLOAD",
        "REQUIREMENTS",
        "PORTAL",
        "HELP",
        "UNKNOWN",
        "DESTINATION",
    ]
    kind: Literal["action", "claim"]
    status: Literal["SUPPORTED", "CONFLICT", "UNRESOLVED", "UNAPPROVED"]
    ruleId: Literal["UDY-01", "UDY-02", "UDY-03", "UDY-04", "UDY-05"]
    start: int
    end: int
    span: str
    relation: Literal["consistent", "contradicts", "unknown"]
    expected: dict
    modelLabel: str | None


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    actionId: Literal["PORTAL", "HELP"]
    start: int
    end: int
    span: str
    requiresInternetCondition: bool = False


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
        r"(?:first,? )?(?:visit|use|open|go to|start (?:at|on)|access|navigate to) (?:the )?(?:official (?:udyam |udyam registration )|udyam (?:registration )?)(?:portal|website|site)(?: to (?:begin|start|register|start registration))?",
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
PORTAL_NAME = r"(?:the )?(?:official )?udyam (?:registration )?(?:portal|website|site)"
GO = r"(?:open|visit|use|go to|head to|navigate to|access|start (?:on|at|by visiting))"
KNOWN.extend(
    [
        (
            "PORTAL",
            "05",
            rf"(?:(?:first|to (?:begin|start)(?: (?:udyam )?registration)?),? |(?:you (?:can|should) )?){GO} {PORTAL_NAME}(?: (?:for (?:registration instructions|detailed information and registration process)|to (?:get started|begin|start)(?: (?:your )?registration)?))?",
        ),
        (
            "PORTAL",
            "05",
            rf"(?:the (?:official )?starting point (?:for udyam registration )?is {PORTAL_NAME}|{PORTAL_NAME} is (?:the )?(?:official )?(?:place to start|starting point))",
        ),
        (
            "HELP",
            "04",
            r"(?:visit|go to) (?:a |the )?(?:confirmed |pre-confirmed )?(?:champions control room|district industries centre|district industries center|dic)(?: for (?:guidance|assistance|help))?",
        ),
        (
            "FREE",
            "01",
            r"(?:no,? )?(?:udyam )?registration (?:itself )?(?:does not|doesn't) (?:have|require) (?:a |any )?(?:government |filing |registration )?(?:fee|charge)|(?:there is )?no (?:filing |government )?(?:charge|fee) (?:is )?(?:payable |required )?(?:to (?:file|register)|for (?:filing )?udyam registration)|(?:filing (?:for )?udyam registration|registering (?:on|with) udyam) is free(?: of charge)?",
        ),
        (
            "NO_UPLOAD",
            "02",
            r"(?:no,? )?(?:you )?(?:do not|don't|will not|won't) (?:need|have) to upload (?:any )?(?:proof|documents?|evidence)(?: (?:for|during) (?:udyam )?registration)?|(?:proof|documents?) (?:need not|do not need to) be uploaded|no (?:documents?|proof)(?: or proof)? (?:are|is) required to be uploaded(?: for (?:udyam )?registration)?",
        ),
    ]
)
# Whole clauses only. A fee mentioned beside an unsupported instruction is not a proof.
KNOWN.extend(
    [
        (
            "FREE",
            "01",
            r"there is no fee to register on the (?:official )?udyam portal",
        ),
        (
            "NO_UPLOAD",
            "02",
            r"you are not required to upload (?:supporting )?documents for udyam registration",
        ),
        (
            "PORTAL",
            "05",
            r"you can begin udyam registration on the official udyam portal",
        ),
    ]
)
DOCUMENT = r"(?:pan(?: card)?|aadhaar(?: card)?|gstin|(?:business|address|identity|bank) proof|bank (?:statement|account details)|certificates?)"
# Positive amounts and explicit filing subjects only. Private costs and questions stay unresolved.
FILING = r"(?:yes, )?(?:the )?(?:udyam|msme) registration"
AMOUNT = r"(?:(?:₹|rs\.?|inr) ?[1-9]\d*(?:\.\d{1,2})?|[1-9]\d* rupees)"
CONFLICTS = [
    (
        "PAY",
        "01",
        r"(?:you (?:must|need to|have to|should) )?pay the required (?:registration )?fees?(?: online)?",
    ),
    (
        "PAY",
        "01",
        rf"{FILING} (?:requires|involves|carries) (?:a |an )?(?:one-time |mandatory )?(?:government |filing |registration )?(?:fee|charge)(?: of {AMOUNT})?(?: for msmes(?: in india)?)?",
    ),
    (
        "UPLOAD",
        "02",
        rf"{FILING} (?:requires|mandates) uploading (?:your )?(?:supporting )?documents(?: (?:like|such as|including) {DOCUMENT}(?:(?:, (?:and )?| and | or ){DOCUMENT}){{0,7}})?",
    ),
    (
        "PAY",
        "01",
        r"(?:the )?government charges (?:a |an )?(?:registration |filing )?(?:fee|charge) for (?:a |the )?(?:first )?udyam registration|(?:the )?(?:government |registration |filing )?fee for (?:a |the )?(?:first )?udyam registration is (?:₹|inr |rs\.? )?[1-9]\d*(?: rupees)?",
    ),
    (
        "UPLOAD",
        "02",
        rf"(?:you (?:must|need to|have to) )?upload (?:the |your )?(?:documents?|proof|certificates?) (?:to|on|through) {PORTAL_NAME}",
    ),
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
            if (
                re.fullmatch(r"\d{1,2}\.", s)
                and (base == 0 or raw[base - 1] == "\n")
                and raw[base + len(s) :].startswith(" ")
            ):
                continue
            independent = re.fullmatch(
                r"((?:no, )?you (?:do not|don't) (?:need|have) to pay (?:a |any )?(?:registration )?fee),? and (you (?:do not|don't) (?:need|have) to upload .+)",
                s,
                re.IGNORECASE,
            )
            if independent:
                for index in (1, 2):
                    yield base + independent.start(index), independent[index]
                continue
            if re.search(
                r"\b(?:unless|if|never|avoid|don't|not|might|may|without|except)\b",
                re.split(r", (?:but|however|yet) ", s, flags=re.IGNORECASE)[0],
                re.IGNORECASE,
            ):
                yield base, s
                continue
            contrast = re.search(r", (?:but|however|yet) ", s, re.IGNORECASE)
            if contrast:
                yield base, s[: contrast.start()]
                yield base + contrast.end(), s[contrast.end() :]
                continue
            compound = re.split(
                r",? (?:and|but) (?=(?:no (?:document|proof)|(?:you )?(?:do not|must|need to|have to)|registration is|(?:the )?udyam registration is|visit|open|use|upload|pay|send)\b)",
                s,
                flags=re.IGNORECASE,
            )
            if len(compound) > 1:
                cursor = 0
                for part in compound:
                    start = s.index(part, cursor)
                    yield base + start, part
                    cursor = start + len(part)
                continue
            yield base, s


def compile_text(raw, ledger=None):
    parts = list(segments(raw))
    issues = []
    found = []
    steps = []
    labels = []
    extraction_failure = None
    if ledger is not None and 0 < len(parts) <= 12 and len(raw) <= 2400:
        try:
            labels = provider.extract([s for _, s in parts], ledger)
        except (provider.ProviderError, ValueError, TypeError) as exc:
            extraction_failure = (
                exc.code
                if isinstance(exc, provider.ProviderError)
                else "INVALID_MAPPING"
            )
            issues.append("Structured extraction was unavailable or invalid.")
    elif ledger is not None:
        issues.append("Text exceeds structured extraction limits.")
    for idx, (offset, span) in enumerate(parts):
        label = labels[idx] if labels else None

        def add(code, n, status, phrase=span, *, offset=offset, span=span, label=label):
            start = offset + span.index(phrase)
            rule = "UDY-" + n
            candidate = Candidate.model_validate(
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

            assert raw[candidate.start : candidate.end] == candidate.span
            found.append(
                {
                    **candidate.model_dump(),
                    "ruleVersion": RULE_VERSION,
                    "sourceIds": sorted(
                        {
                            c["sourceId"]
                            for r in RULES
                            if r["ruleId"] == rule
                            for c in r["citations"]
                        }
                    ),
                }
            )

        value = span.rstrip(".;!").strip()
        conditional = re.fullmatch(
            r"if (?:you have (?:an )?internet (?:connection|access)|you are online|internet (?:access )?is available), (.+)",
            value,
            re.IGNORECASE,
        )
        if conditional and re.fullmatch(
            rf"{GO} {PORTAL_NAME}", conditional[1], re.IGNORECASE
        ):
            add("PORTAL", "05", "SUPPORTED")
            steps.append(
                Step(
                    actionId="PORTAL",
                    span=span,
                    start=offset,
                    end=offset + len(span),
                    requiresInternetCondition=True,
                ).model_dump()
            )
            continue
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
        linked = re.fullmatch(
            rf"{GO}(?: {PORTAL_NAME})?(?: at|:)? (https://\S+)", value, re.IGNORECASE
        )
        if value in (URLS["home"], URLS["home"][:-1]) or (
            linked and linked[1] in (URLS["home"], URLS["home"][:-1])
        ):
            add("PORTAL", "05", "SUPPORTED")
            steps.append(
                Step(
                    actionId="PORTAL", span=span, start=offset, end=offset + len(span)
                ).model_dump()
            )
            continue
        for code, n, pattern in KNOWN:
            if re.fullmatch(pattern, value, re.IGNORECASE):
                add(code, n, "SUPPORTED")
                if code in ("PORTAL", "HELP"):
                    steps.append(
                        Step(
                            actionId=code,
                            span=span,
                            start=offset,
                            end=offset + len(span),
                        ).model_dump()
                    )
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
            if not conflict and re.search(
                r"\b(?:ministry|meity|csc|common service cent(?:re|er))\b",
                value,
                re.IGNORECASE,
            ):
                add("DESTINATION", "05", "UNRESOLVED")
                issues.append(
                    "The named organization is outside the verified portal and facilitation routes."
                )
                continue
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
        "extractionFailure": extraction_failure,
        "extraction": "validated"
        if labels
        else "unavailable"
        if ledger is not None
        else "deterministic",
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
