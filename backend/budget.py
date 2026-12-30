"""Atomic restart-safe reservations for a single persistent jury workspace."""

import os
import uuid
from decimal import ROUND_CEILING, Decimal, InvalidOperation

from . import config, store


def micros(value):
    d = Decimal(str(value))
    if not d.is_finite() or d < 0:
        raise ValueError("Invalid spending amount")
    return int((d * 1000000).to_integral_value(rounding=ROUND_CEILING))


def caps():
    try:
        values = tuple(
            micros(os.getenv(k, "0"))
            for k in ("JURY_SPEND_CAP_USD", "JURY_DAILY_CAP_USD")
        )
        if not all(values):
            raise ValueError("Positive durable jury caps required")
        return values
    except (ValueError, InvalidOperation) as exc:
        raise ValueError("Positive finite durable jury spending caps required") from exc


def reserve(record):
    if not config.PUBLIC and not os.path.ismount(config.DB.parent):
        raise ValueError(
            "Paid jury inference requires a mounted persistent database directory"
        )
    total, daily = caps()
    amount = micros(record["reservedUSD"])
    key = uuid.uuid4().hex
    with store.connection() as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS jury_spend (id TEXT PRIMARY KEY, at TEXT NOT NULL, reserved INTEGER NOT NULL, charged INTEGER, model TEXT NOT NULL)"
        )
        db.execute("BEGIN IMMEDIATE")
        day = config.now()[:10]
        used, today = db.execute(
            "SELECT COALESCE(SUM(COALESCE(charged,reserved)),0),COALESCE(SUM(CASE WHEN substr(at,1,10)=? THEN COALESCE(charged,reserved) ELSE 0 END),0) FROM jury_spend",
            (day,),
        ).fetchone()
        if used + amount > total or today + amount > daily:
            raise ValueError("Durable jury spending cap exhausted")
        db.execute(
            "INSERT INTO jury_spend VALUES(?,?,?,?,?)",
            (key, config.now(), amount, None, record["request"]["model"]),
        )
    return key


def settle(key, cost):
    if cost is None:
        return  # Unknown costs keep their full reservation across restarts.
    try:
        amount = micros(cost)
    except (ValueError, InvalidOperation):
        return
    with store.connection() as db:
        db.execute("UPDATE jury_spend SET charged=? WHERE id=?", (amount, key))
