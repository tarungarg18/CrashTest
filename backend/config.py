import hashlib
import json
import os
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DB = Path(os.getenv("DATABASE", "data/crashtest.sqlite"))
MODEL_URL = os.getenv("MODEL_URL", "http://127.0.0.1:8091/v1").rstrip("/")
MODEL_ID = os.getenv("MODEL_ID", "qwen2.5-1.5b-instruct-q4_k_m")
PROVIDER = os.getenv("AI_PROVIDER", "local")
MODE = os.getenv("DEPLOYMENT_MODE", "local")
if MODE not in ("local", "jury", "public"):
    raise ValueError("Unknown deployment mode")
PUBLIC = MODE == "public"
DEPLOYED = MODE in ("jury", "public")
PUBLIC_ORIGIN = os.getenv("PUBLIC_ORIGIN", "").rstrip("/")
if PROVIDER not in ("local", "openrouter"):
    raise ValueError("Unknown AI_PROVIDER")
CLOUD = PROVIDER == "openrouter"
ROUTER_KEY = os.getenv("OPENROUTER_API_KEY", "") if CLOUD else ""
if CLOUD:
    MODEL_ID = os.getenv("OPENROUTER_TARGET_MODEL", "qwen/qwen3-32b")
EXTRACTOR = (
    os.getenv("OPENROUTER_EXTRACTOR_MODEL", "mistralai/mistral-small-3.1-24b-instruct")
    if CLOUD
    else MODEL_ID
)
MODEL_KEY = os.getenv("MODEL_KEY", "")
GATE_KEY = os.getenv("GATE_KEY", "")
MAX_CALLS = min(120, max(3, int(os.getenv("MAX_CALLS", "60"))))
TIMEOUT = min(180, max(2, int(os.getenv("MODEL_TIMEOUT", "90"))))
TTL = min(48, max(1, int(os.getenv("SOURCE_TTL_HOURS", "24"))))
PORTAL = "https://www.udyamregistration.gov.in/"
URLS = {"home": PORTAL, "important": PORTAL + "Important.aspx"}


def now():
    return datetime.now(UTC).isoformat()


def digest(obj):
    return hashlib.sha256(
        json.dumps(
            obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


@lru_cache(maxsize=1)
def revision():
    return digest(
        {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted((ROOT / "backend").glob("*.py"))
        }
    )
