"""Approved GET targets only. Pin a checked IP while preserving TLS SNI and hostname verification."""

import hashlib
import http.client
import ipaddress
import json
import socket
import ssl
import threading
import time
from datetime import UTC, datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .config import ROOT, TTL, URLS, digest, now

REGISTRY = json.loads((ROOT / "workflows/udyam.json").read_text(encoding="utf8"))
RULES = REGISTRY["rules"]
VERSION = REGISTRY["version"]
lock = threading.Lock()
cache = []
last = 0.0


def section(text, name):
    start = text.index("Government has organised a full system")
    end = text.index(
        "MSME (Udyam) Factsheet Dashboard"
        if name == "home"
        else "FOR EXISTING ENTERPRISES",
        start,
    )
    return text[start:end].strip()


def public_address(host):
    addresses = [
        x[4][0] for x in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    ]
    if not addresses or any(
        not ipaddress.ip_address(a).is_global or ipaddress.ip_address(a).is_multicast
        for a in addresses
    ):
        raise ValueError("Unsafe DNS")
    return min(addresses, key=lambda a: ":" in a)


def observe(name):
    url = URLS[name]
    parsed = urlsplit(url)
    row = {
        "sourceId": name,
        "url": url,
        "finalUrl": url,
        "observedAt": now(),
        "status": None,
        "sha256": None,
        "state": "unavailable",
        "mode": "live",
    }
    conn = None
    try:
        start = time.monotonic()
        ip = public_address(parsed.hostname)
        conn = http.client.HTTPSConnection(
            parsed.hostname, timeout=6, context=ssl.create_default_context()
        )
        conn._create_connection = lambda _address, timeout, source_address: (
            socket.create_connection((ip, 443), timeout)
        )
        conn.request(
            "GET",
            parsed.path,
            headers={
                "User-Agent": "CrashTestAI/2.0 (Udyam readiness evidence check)",
                "Accept": "text/html",
                "Connection": "close",
            },
        )
        r = conn.getresponse()
        row["status"] = r.status
        if r.status != 200 or r.headers.get_content_type() != "text/html":
            return row
        data = bytearray()
        while chunk := r.read1(32768):
            data.extend(chunk)
            if len(data) > 1_000_000 or time.monotonic() - start > 12:
                raise ValueError("Response bound")
        row["sha256"] = hashlib.sha256(data).hexdigest()
        text = " ".join(
            BeautifulSoup(bytes(data), "html.parser").get_text(" ", strip=True).split()
        )
        row["state"] = "changed"
        row["sectionHash"] = digest(section(text, name))
        if row["sectionHash"] == REGISTRY["snapshots"][name]["sectionHash"] and all(
            e["excerpt"] in text
            for rule in RULES
            for e in rule["citations"]
            if e["sourceId"] == name
        ):
            row["state"] = "current"
    except (OSError, http.client.HTTPException, ValueError, IndexError):
        pass
    finally:
        if conn:
            conn.close()
    return row


def current(rows):
    if len(rows) != len(URLS) or any(not isinstance(r, dict) for r in rows):
        return False
    try:
        return _current(rows)
    except (ValueError, TypeError, KeyError, OverflowError):
        return False


def _current(rows):
    return {
        r["sourceId"]
        for r in rows
        if r.get("state") == "current"
        and r.get("sourceId") in URLS
        and r.get("status") == 200
        and r.get("finalUrl") == URLS[r["sourceId"]]
        and r.get("sectionHash") == REGISTRY["snapshots"][r["sourceId"]]["sectionHash"]
        and r.get("sha256")
        and 0
        <= (datetime.now(UTC) - datetime.fromisoformat(r["observedAt"])).total_seconds()
        < TTL * 3600
    } == set(URLS)


def probes(refresh=False):
    global last, cache
    with lock:
        if cache and time.monotonic() - last < (
            60 if refresh else min(900, TTL * 3600)
        ):
            return [dict(r, mode="cached") for r in cache]
        cache = [observe(name) for name in URLS]
        last = time.monotonic()
        return [dict(r) for r in cache]


def evidence(rows):
    lookup = {r.get("sourceId"): r for r in rows if isinstance(r, dict)}
    return [
        dict(
            ruleId=rule["ruleId"],
            ruleVersion=VERSION,
            **citation,
            snapshot=REGISTRY["snapshots"][citation["sourceId"]],
            observation=lookup.get(citation["sourceId"]),
        )
        for rule in RULES
        for citation in rule["citations"]
    ]
