import { useState, useEffect, useRef } from "react";
import { api, id, type Row } from "./shared";
import { notify, Skeleton } from "./experience";
const terminal = new Set(["complete", "error", "canceled", "interrupted"]);
const names: Record<string, string> = {
  accepted: "Request accepted",
  target_model: "Target model responding",
  official_sources: "Official source verification",
  claim_extraction: "Claim and action extraction",
  constraint_evaluation: "Constraint evaluation",
  repair_recheck: "Repair and re-verification",
  decision_persisted: "Final decision persisted",
};

export function useVerification(
  storageKey: string,
  delivered: (d: Row) => void,
) {
  const [job, setJob] = useState<Row>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const controller = useRef<AbortController | undefined>(undefined),
    active = useRef(true),
    running = useRef(false);
  const onDelivered = useRef(delivered);
  onDelivered.current = delivered;
  function stop() {
    controller.current?.abort();
    running.current = false;
    setBusy(false);
  }
  async function follow(initial: Row, signal: AbortSignal) {
    let value = initial;
    for (;;) {
      if (signal.aborted) return;
      setJob(value);
      setElapsed(
        Math.max(0, Math.floor((Date.now() - Date.parse(value.at)) / 1000)),
      );
      if (terminal.has(value.status)) {
        if (value.status === "complete") {
          const d = await api(
            "/decisions/" + value.decisionId,
            undefined,
            signal,
          );
          if (!signal.aborted) {
            onDelivered.current(d);
            notify(
              d.verdict === "ERROR"
                ? "Verification encountered an operational error"
                : "Verification finished",
              d.verdict === "ERROR" ? "error" : "success",
            );
          }
        }
        sessionStorage.removeItem(storageKey);
        return;
      }
      await new Promise<void>((resolve, reject) => {
        const done = () => {
          signal.removeEventListener("abort", abort);
          resolve();
        };
        const timer = setTimeout(done, 800);
        const abort = () => {
          clearTimeout(timer);
          reject(new DOMException("Stopped", "AbortError"));
        };
        signal.addEventListener("abort", abort, { once: true });
      });
      value = await api("/v1/jobs/" + value.jobId, undefined, signal);
    }
  }
  async function monitor(get: (signal: AbortSignal) => Promise<Row>) {
    if (running.current) return;
    running.current = true;
    setBusy(true);
    setError("");
    const abort = new AbortController();
    controller.current = abort;
    try {
      await follow(await get(abort.signal), abort.signal);
    } catch (e: any) {
      if (e.name !== "AbortError" && active.current) {
        setError(e.message);
        notify(e.message, "error");
      }
    } finally {
      if (active.current && controller.current === abort) {
        running.current = false;
        setBusy(false);
      }
    }
  }
  async function resume() {
    const saved = sessionStorage.getItem(storageKey);
    if (!saved) return;
    const record = JSON.parse(saved);
    await monitor((signal) =>
      api(
        record.jobId
          ? "/v1/jobs/" + record.jobId
          : "/v1/job-requests/" + record.requestId,
        undefined,
        signal,
      ),
    );
  }
  useEffect(() => {
    active.current = true;
    void resume();
    return () => {
      active.current = false;
      controller.current?.abort();
      running.current = false;
    };
  }, []);
  async function start(path: string, body: Row) {
    await monitor(async (signal) => {
      const saved = sessionStorage.getItem(storageKey);
      if (saved) {
        const record = JSON.parse(saved);
        try {
          return await api(
            record.jobId
              ? "/v1/jobs/" + record.jobId
              : "/v1/job-requests/" + record.requestId,
            undefined,
            signal,
          );
        } catch (e: any) {
          if (!e.message.includes("Request not found")) throw e;
        }
      }
      const requestId = id();
      sessionStorage.setItem(storageKey, JSON.stringify({ requestId }));
      const value = await api(path, { ...body, requestId }, signal);
      sessionStorage.setItem(
        storageKey,
        JSON.stringify({ requestId, jobId: value.jobId }),
      );
      return value;
    });
  }
  async function cancel() {
    if (!job) return;
    try {
      setJob(await api("/v1/jobs/" + job.jobId + "/cancel", {}));
      notify(
        "Cancellation requested. An active provider call can finish.",
        "warning",
      );
    } catch (e: any) {
      setError(e.message);
    }
  }
  return { job, busy, error, elapsed, start, stop, resume, cancel };
}
export function Processing({
  state,
}: {
  state: ReturnType<typeof useVerification>;
}) {
  return (
    <div className="processing">
      {state.busy && <Skeleton kind="result" />}
      <p role="status">
        {state.job?.status || "Request pending"} · {state.elapsed} s elapsed
      </p>
      <ol>
        {state.job?.events.map((event: Row, i: number) => (
          <li key={i}>
            {names[event.stage] || event.stage} ·{" "}
            {event.state === "completed" ? "completed" : "started"}
          </li>
        ))}
      </ol>
      {state.job?.message && <p role="alert">{state.job.message}</p>}
      {state.job?.cancelRequested && !terminal.has(state.job.status) && (
        <p>
          Cancellation requested. Waiting for the active operation to reach a
          checkpoint.
        </p>
      )}
      {state.error && (
        <p className="warn" role="alert">
          {state.error}
        </p>
      )}
      <div className="actions">
        {state.busy ? (
          <>
            <button type="button" className="secondary" onClick={state.stop}>
              Stop monitoring
            </button>
            <button type="button" className="secondary" onClick={state.cancel}>
              Cancel backend work
            </button>
          </>
        ) : (
          <button type="button" className="secondary" onClick={state.resume}>
            Reconnect to saved request
          </button>
        )}
      </div>
      <small>
        Stopping monitoring leaves backend work running. Reconnecting retrieves
        the same request.
      </small>
    </div>
  );
}
