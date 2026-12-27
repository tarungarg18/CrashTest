import { useData, Wait, Json, type Row } from "./shared";
import { Tooltip } from "./experience";
export function Health() {
  const { data, error, load } = useData("/api/health");
  return (
    <section className="panel">
      <h2>
        Local service health{" "}
        <Tooltip label="Operational counts since this backend process started. These counts do not measure scientific accuracy.">
          ?
        </Tooltip>
      </h2>
      {!data ? (
        <Wait error={error} />
      ) : (
        <>
          <p>
            Backend {data.backend} ·{" "}
            {Object.entries(data.active)
              .map(([k, v]) => k + " " + v)
              .join(" · ") || "No active work"}
          </p>
          <p>
            {data.counts.requests || 0} HTTP requests ·{" "}
            {data.counts.failedHTTP || 0} failed HTTP requests ·{" "}
            {data.counts.rateLimited || 0} rate limits
          </p>
          <p>
            HTTP latency p50 {data.httpLatencyMs.p50 ?? "unavailable"} ms · p95{" "}
            {data.httpLatencyMs.p95 ?? "unavailable"} ms ·{" "}
            {data.sampledRequests} samples
          </p>
          {data.sources.length ? (
            data.sources.map((s: Row) => (
              <p key={s.sourceId}>
                {s.sourceId} · {s.state} · {s.observedAt} · {s.mode}
              </p>
            ))
          ) : (
            <p>No source observation in this process yet.</p>
          )}
          <p>
            Recent sample of {data.recentDecisionSample} decisions ·{" "}
            {data.providerCallsInSample} provider calls · reported USD{" "}
            {data.reportedCostUSD ?? "unavailable"} ·{" "}
            {data.unpricedCallsInSample} calls without reported price
          </p>
          <Json data={data.ratePoliciesPerMinute} label="Endpoint limits" />
        </>
      )}
      <button className="secondary" onClick={load}>
        Refresh health
      </button>
    </section>
  );
}
