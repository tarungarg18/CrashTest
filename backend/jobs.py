"""Durable local job status with bounded admission and cooperative cancellation."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

from fastapi import APIRouter, HTTPException

from . import config, demo, gate, operations, store
from .models import Advice, Control, Question

router = APIRouter()
pool = ThreadPoolExecutor(max_workers=2)
lock = threading.RLock()
admission_lock = threading.Lock()
TERMINAL = {"complete", "error", "canceled", "interrupted"}


class Canceled(Exception):
    pass


def snapshot(job):
    return {k: v for k, v in job.items() if k != "input"}


def submit(req, origin):
    def create():
        return {
            "jobId": "J-" + uuid.uuid4().hex,
            "requestId": req.requestId,
            "status": "accepted",
            "origin": origin,
            "at": config.now(),
            "events": [{"stage": "accepted", "state": "completed", "at": config.now()}],
            "cancelRequested": False,
            "decisionId": None,
        }

    # Capacity is acquired before storing a new job. Retries return their stored status.
    reserved = False

    def admitted():
        nonlocal reserved

        def public_create():
            demo.admit(req)
            return create()

        value = reserve(public_create)
        reserved = True
        return value

    with admission_lock:
        try:
            existing = store.once(
                "job",
                "job:" + req.requestId,
                {"input": req.model_dump(), "origin": origin},
                admitted,
            )
        except Exception:
            if reserved:
                operations.inference.release()
            raise
        job, new = existing
        if new:
            try:
                pool.submit(copy_context().run, execute, job, req)
            except Exception:
                operations.inference.release()
                job["status"] = "error"
                store.update_job(job)
                raise
    return snapshot(job)


def reserve(create):
    if not operations.inference.acquire(blocking=False):
        raise HTTPException(
            429,
            {"code": "CAPACITY_EXHAUSTED", "message": "Verification capacity is busy."},
            headers={"Retry-After": "2"},
        )
    try:
        return create()
    except Exception:
        operations.inference.release()
        raise


def execute(job, req):
    with operations.lock:
        operations.inflight["jobs"] += 1

    def stage(name, state):
        with lock:
            current = store.read(job["jobId"], "job")
            if current["cancelRequested"]:
                raise Canceled()
            job["events"].append({"stage": name, "state": state, "at": config.now()})
            job["status"] = "running"
            store.update_job(job)

    try:
        with lock:
            if store.read(job["jobId"], "job")["cancelRequested"]:
                raise Canceled()

        def decide():
            return gate.decide(req, job["origin"], on_stage=stage)

        d, _ = store.once(
            "decision",
            "gate:" + req.requestId,
            {"input": req.model_dump(), "origin": job["origin"]},
            decide,
        )
        with lock:
            # A completed gate decision wins a late cancellation request.
            job.update(status="complete", decisionId=d["decisionId"])
            job["events"].append(
                {
                    "stage": "decision_persisted",
                    "state": "completed",
                    "at": config.now(),
                }
            )
            store.update_job(job)
    except Canceled:
        with lock:
            job["status"] = "canceled"
            job["cancelRequested"] = True
            store.update_job(job)
    except Exception:  # noqa: BLE001 -- persist an explicit terminal state for worker failures
        with lock:
            job.update(
                status="error",
                message="The operation failed. Check the local service. Automatic inference retry is disabled.",
            )
            store.update_job(job)
    finally:
        with operations.lock:
            operations.inflight["jobs"] -= 1
        operations.inference.release()


@router.post("/v1/jobs/respond", status_code=202)
def respond(req: Question):
    return submit(req, "live_app")


@router.post("/v1/jobs/check", status_code=202)
def check(req: Advice):
    return submit(req, "external")


@router.post("/v1/jobs/control", status_code=202)
def control(req: Control):
    return submit(req, "authored_control")


@router.get("/v1/jobs/{key}")
def read(key: str):
    return snapshot(store.read(key, "job"))


@router.get("/v1/job-requests/{request_id}")
def request_status(request_id: str):
    return snapshot(store.request_artifact("job:" + request_id))


@router.post("/v1/jobs/{key}/cancel")
def cancel(key: str):
    with lock:
        job = store.read(key, "job")
        if job["status"] not in TERMINAL:
            job["cancelRequested"] = True
            store.update_job(job)
        return snapshot(job)


def recover():
    for run in store.items("run"):
        if run["status"] not in {"complete", "canceled", "error", "interrupted"}:
            run.update(
                status="interrupted",
                stopReason="Server restarted; reconcile stored calls. No automatic paid retry.",
            )
            store.update_run(run)
    for job in store.items("job"):
        if job["status"] not in TERMINAL:
            job.update(
                status="interrupted",
                message="The server restarted. Reconcile this request before starting another inference.",
            )
            store.update_job(job)
