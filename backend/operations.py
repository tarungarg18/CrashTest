"""Bounded controls and aggregate operational counters for a single local process."""

import logging
import math
import os
import threading
import time
from collections import Counter, deque
from contextlib import contextmanager

from fastapi import HTTPException

log = logging.getLogger("crashtest.operations")
if not log.handlers:
    log.addHandler(logging.StreamHandler())
log.setLevel(logging.INFO)
log.propagate = False
lock = threading.RLock()
buckets = {}
counts = Counter()
latencies = deque(maxlen=500)
inflight = Counter()
inference = threading.BoundedSemaphore(2)
experiments = threading.BoundedSemaphore(1)
LIMITS = {
    "login": 8,
    "generate": 12,
    "verify": 40,
    "experiment": 4,
    "refresh": 2,
    "read": 180,
    "export": 30,
}
MAX_BUCKETS = 1024
metadata_cache = {}
metadata_lock = threading.Lock()


def metadata(name, version, create, ttl=3):
    """Cache workspace metadata only. Never used for gate decisions or source authorization."""
    with metadata_lock:
        entry = metadata_cache.get(name)
        now = time.monotonic()
        if entry and entry[0] == version and now - entry[1] < ttl:
            return entry[2]
        value = create()
        metadata_cache[name] = (version, now, value)
        return value


def policy(method, path):
    if method == "POST":
        if path in ("/v1/assistant/respond", "/v1/jobs/respond"):
            return "generate"
        if path == "/runs":
            return "experiment"
        if path == "/sources/refresh":
            return "refresh"
        return "verify"
    return "export" if path.endswith((".json", ".csv")) else "read"


def admit(client, group, now=None):
    now = time.monotonic() if now is None else now
    limit = max(1, int(os.getenv("RATE_" + group.upper(), str(LIMITS[group]))))
    with lock:
        for key in list(buckets):
            q = buckets[key]
            while q and q[0] <= now - 60:
                q.popleft()
            if not q:
                del buckets[key]
        key = (client, group)
        if key not in buckets and len(buckets) >= MAX_BUCKETS:
            counts["rateLimited"] += 1
            return 60
        q = buckets.setdefault(key, deque())
        if len(q) >= limit:
            counts["rateLimited"] += 1
            return max(1, math.ceil(q[0] + 60 - now))
        q.append(now)
    return None


def clear():
    with lock:
        buckets.clear()


@contextmanager
def capacity(semaphore, group):
    if not semaphore.acquire(blocking=False):
        with lock:
            counts["capacityRejected"] += 1
        raise HTTPException(
            429,
            {
                "code": "CAPACITY_EXHAUSTED",
                "message": "Local capacity is busy. Retry after the current work finishes.",
            },
            headers={"Retry-After": "2"},
        )
    with lock:
        inflight[group] += 1
    try:
        yield
    finally:
        with lock:
            inflight[group] -= 1
        semaphore.release()


def observed(status, elapsed):
    with lock:
        counts["requests"] += 1
        counts["successfulHTTP" if status < 400 else "failedHTTP"] += 1
        latencies.append(elapsed)


def health():
    with lock:
        values = sorted(latencies)
        return {
            "counts": dict(counts),
            "active": dict(inflight),
            "sampledRequests": len(values),
            "httpLatencyMs": {
                "p50": values[len(values) // 2] if values else None,
                "p95": values[min(len(values) - 1, math.ceil(0.95 * len(values)) - 1)]
                if values
                else None,
            },
            "ratePoliciesPerMinute": {
                k: int(os.getenv("RATE_" + k.upper(), str(v)))
                for k, v in LIMITS.items()
            },
            "scope": "Single process since startup. HTTP status counts are operational, separate from gate verdicts.",
        }
