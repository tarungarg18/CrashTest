import json
import sqlite3
import threading
from contextlib import contextmanager

from fastapi import HTTPException

from . import config


@contextmanager
def connection():
    config.DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.DB, timeout=8)
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY, kind TEXT NOT NULL, request TEXT UNIQUE, fingerprint TEXT, payload TEXT NOT NULL)"
            )
            yield db
    finally:
        db.close()


def put(kind, key, payload, request=None, fingerprint=None):
    with connection() as db:
        db.execute(
            "INSERT INTO artifacts VALUES(?,?,?,?,?)",
            (key, kind, request, fingerprint, json.dumps(payload)),
        )


def update_run(run):
    with connection() as db:
        db.execute(
            "UPDATE artifacts SET payload=? WHERE id=? AND kind='run'",
            (json.dumps(run), run["runId"]),
        )


def read(key, kind="decision"):
    with connection() as db:
        row = db.execute(
            "SELECT payload FROM artifacts WHERE id=? AND kind=?", (key, kind)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Artifact not found")
    return json.loads(row[0])


def items(kind="decision"):
    with connection() as db:
        return [
            json.loads(row[0])
            for row in db.execute(
                "SELECT payload FROM artifacts WHERE kind=? ORDER BY rowid DESC",
                (kind,),
            )
        ]


locks = [threading.Lock() for _ in range(97)]


def once(kind, request, body, create):
    fingerprint = config.digest(body)
    previous_key = request
    request = config.digest(request)
    with locks[hash(request) % len(locks)]:
        with connection() as db:
            row = db.execute(
                "SELECT fingerprint,payload FROM artifacts WHERE request IN (?,?)",
                (request, previous_key),
            ).fetchone()
        if row:
            if row[0] != fingerprint:
                raise HTTPException(
                    409, "This request ID is already used with different input."
                )
            return json.loads(row[1]), False
        obj = create()
        put(
            kind,
            obj["decisionId" if kind == "decision" else "runId"],
            obj,
            request,
            fingerprint,
        )
        return obj, True
