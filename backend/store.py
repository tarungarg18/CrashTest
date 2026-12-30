import json
import sqlite3
import threading
from contextlib import contextmanager

from fastapi import HTTPException

from . import config, privacy

generation = 0
revision_lock = threading.Lock()


def changed():
    global generation
    with revision_lock:
        generation += 1


@contextmanager
def connection():
    config.DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.DB, timeout=8)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA busy_timeout=8000")
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS artifacts (id TEXT PRIMARY KEY, kind TEXT NOT NULL, request TEXT UNIQUE, fingerprint TEXT, payload TEXT NOT NULL)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS artifacts_kind_id ON artifacts(kind,id)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS artifacts_history ON artifacts(kind,json_extract(payload,'$.at'),id)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS public_ownership (artifact TEXT PRIMARY KEY, owner TEXT NOT NULL)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS public_owner_lookup ON public_ownership(owner,artifact)"
            )
            yield db
    finally:
        db.close()


def put(kind, key, payload, request=None, fingerprint=None):
    if config.PUBLIC and privacy.owner.get() == privacy.DENY:
        raise HTTPException(403, "Missing artifact ownership scope")
    with connection() as db:
        db.execute(
            "INSERT INTO artifacts VALUES(?,?,?,?,?)",
            (key, kind, request, fingerprint, json.dumps(payload)),
        )
        if config.PUBLIC and privacy.owner.get() is not None:
            db.execute(
                "INSERT INTO public_ownership VALUES(?,?)", (key, privacy.owner.get())
            )
    changed()


def update_run(run):
    if config.PUBLIC:
        read(run["runId"], "run")
    with connection() as db:
        db.execute(
            "UPDATE artifacts SET payload=? WHERE id=? AND kind='run'",
            (json.dumps(run), run["runId"]),
        )
    changed()


def read(key, kind="decision"):
    clause, values = privacy.condition()
    with connection() as db:
        row = db.execute(
            "SELECT payload FROM artifacts WHERE id=? AND kind=? AND " + clause,
            (key, kind, *values),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Artifact not found")
    return json.loads(row[0])


def items(kind="decision"):
    clause, values = privacy.condition()
    with connection() as db:
        return [
            json.loads(row[0])
            for row in db.execute(
                "SELECT payload FROM artifacts WHERE kind=? AND "
                + clause
                + " ORDER BY rowid DESC",
                (kind, *values),
            )
        ]


def metric_rows():
    """Select only metadata used by the operations population summaries."""
    fields = ("origin", "model", "ruleVersion", "appRevision", "elapsedMs", "verdict")
    select = ", ".join("json_extract(payload,'$." + field + "')" for field in fields)
    clause, values = privacy.condition()
    with connection() as db:
        rows = db.execute(
            "SELECT "
            + select
            + ", json_extract(payload,'$.context.language'), json_extract(payload,'$.linkChecks'), "
            "COALESCE(length(json_extract(payload,'$.revised')),0)>0, "
            "(SELECT json_extract(value,'$.request.model') FROM json_each(payload,'$.calls') WHERE json_extract(value,'$.role')='compiler' LIMIT 1) "
            ", json_extract(payload,'$.findings'), json_extract(payload,'$.delivery.status') FROM artifacts WHERE kind='decision' AND "
            + clause,
            values,
        ).fetchall()
    return [
        {
            **dict(zip(fields, row[:6], strict=True)),
            "context": {"language": row[6]},
            "linkChecks": json.loads(row[7] or "[]"),
            "revised": bool(row[8]),
            "confirmedConflict": any(
                f.get("status") == "CONFLICT" for f in json.loads(row[10] or "[]")
            ),
            "deliveryStatus": row[11] or "UNRECORDED",
            "calls": [{"role": "compiler", "request": {"model": row[9]}}]
            if row[9]
            else [],
        }
        for row in rows
    ]


locks = [threading.Lock() for _ in range(97)]


def once(kind, request, body, create):
    if config.PUBLIC and privacy.owner.get() == privacy.DENY:
        raise HTTPException(403, "Missing artifact ownership scope")
    fingerprint = config.digest(body)
    request = privacy.namespace(request)
    previous_key = request
    request = config.digest(request)
    with locks[hash(request) % len(locks)]:
        clause, values = privacy.condition()
        with connection() as db:
            row = db.execute(
                "SELECT fingerprint,payload FROM artifacts WHERE request IN (?,?) AND "
                + clause,
                (request, previous_key, *values),
            ).fetchone()
        if row:
            if row[0] != fingerprint:
                raise HTTPException(
                    409, "This request ID is already used with different input."
                )
            return json.loads(row[1]), False
        if config.DEPLOYED and kind == "decision":
            # Persist intent before paid work; an uncertain restart cannot bill again.
            with connection() as db:
                db.execute(
                    "CREATE TABLE IF NOT EXISTS jury_requests (request TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)"
                )
                inserted = db.execute(
                    "INSERT OR IGNORE INTO jury_requests VALUES(?,?)",
                    (request, fingerprint),
                ).rowcount
            if not inserted:
                raise HTTPException(
                    409,
                    "This request may already have started. Reconcile its provider calls before creating another request; automatic retry is disabled.",
                )
        obj = create()
        put(
            kind,
            obj[{"decision": "decisionId", "job": "jobId"}.get(kind, "runId")],
            obj,
            request,
            fingerprint,
        )
        return obj, True


def update_job(job):
    if config.PUBLIC:
        read(job["jobId"], "job")
    with connection() as db:
        db.execute(
            "UPDATE artifacts SET payload=? WHERE id=? AND kind='job'",
            (json.dumps(job), job["jobId"]),
        )
    changed()


def request_artifact(request, kind="job"):
    clause, values = privacy.condition()
    with connection() as db:
        row = db.execute(
            "SELECT payload FROM artifacts WHERE request=? AND kind=? AND " + clause,
            (config.digest(privacy.namespace(request)), kind, *values),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Request not found")
    return json.loads(row[0])


def page(kind="decision", limit=25, offset=0, verdict=None, origin=None, query=None):
    clauses, values = ["kind=?"], [kind]
    clause, owner_values = privacy.condition()
    clauses.append(clause)
    values.extend(owner_values)
    for field, value in (("verdict", verdict), ("origin", origin)):
        if value:
            clauses.append("json_extract(payload, '$." + field + "')=?")
            values.append(value)
    if query:
        clauses.append("(id LIKE ? OR json_extract(payload,'$.question') LIKE ?)")
        values.extend(["%" + query + "%"] * 2)
    where = " AND ".join(clauses)
    with connection() as db:
        total = db.execute(
            "SELECT COUNT(*) FROM artifacts WHERE " + where, values
        ).fetchone()[0]
        rows = db.execute(
            "SELECT payload FROM artifacts WHERE "
            + where
            + " ORDER BY json_extract(payload,'$.at') DESC,id DESC LIMIT ? OFFSET ?",
            [*values, limit, offset],
        ).fetchall()
    return {
        "items": [json.loads(r[0]) for r in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
