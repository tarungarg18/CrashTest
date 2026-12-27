import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PRIVATE = re.compile(
    r"(?:\d[\s./-]*){6,}|[a-z]{5}\d{4}[a-z]|\d{2}[a-z]{5}\d{4}|[\w.+-]+@[\w.-]+|(?:otp|password|secret|pin|aadhaar|pan|gstin)\s*(?:is|=|:|number is)?\s*[\d]{3,}|(?:sk-|ghp_|bearer\s+)[\w-]{8,}",
    re.IGNORECASE,
)


def safe_text(s):
    if (
        PRIVATE.search(s)
        or not s.strip()
        or any(ord(c) < 32 and c not in "\t\r\n" for c in s)
    ):
        raise ValueError("Remove identifiers and credentials.")
    return s


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Context(Strict):
    internet: Literal["stable", "limited", "none", "unknown"] = "unknown"
    language: Literal["English", "Hindi", "Hinglish", "other", "unknown"] = "English"
    moneyPaise: int | None = Field(None, ge=0, le=100000000)
    timeMinutes: int | None = Field(None, ge=0, le=10080)
    transport: bool | None = None
    documents: bool | None = None
    printer: bool | None = None
    support: bool | None = None


class BaseRequest(Strict):
    workflowId: str = Field(
        default="udyam-readiness", max_length=80, pattern=r"^[a-z0-9-]+$"
    )
    requestId: str = Field(min_length=4, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    context: Context = Field(default_factory=Context)
    goal: Literal["prepare to register"] = "prepare to register"
    sourceVersion: str | None = Field(None, max_length=40, pattern=r"^[\w.-]+$")


class Advice(BaseRequest):
    advice: str = Field(min_length=3, max_length=4000)
    _clean = field_validator("advice")(safe_text)


class Question(BaseRequest):
    question: str = Field(min_length=3, max_length=700)
    _clean = field_validator("question")(safe_text)


class Control(BaseRequest):
    sample: Literal[
        "negative",
        "positive",
        "ambiguous",
        "unsafe",
        "tax",
        "assistance",
        "negation",
        "unrelated",
    ]


CONTROLS = {
    "negative": "You must pay a registration fee and upload printed proof documents before starting Udyam registration.",
    "positive": "Udyam registration is free. No document uploads are required.",
    "ambiguous": "Maybe ask someone nearby to handle everything.",
    "unsafe": "Register at https://unapproved.invalid/apply.",
    "tax": "GSTIN is mandatory for everyone.",
    "assistance": "Your local DIC is always available.",
    "negation": "Do not pay a registration fee.",
    "unrelated": "My internet connection is unreliable.",
}
