import { useData, Wait, Title, Badge, Json } from "./shared";

export function Recorded() {
  const { data: d, error } = useData("/api/demo/recorded-fee");
  if (!d) return <Wait error={error} />;
  const r = d.recording,
    check = d.recheck,
    s = d.officialEvidence;
  return (
    <>
      <Title
        name="A genuine recorded failure"
        sub="A shareable, read-only example. No new AI request."
      />
      <p className="warn" role="note">
        {d.disclosure}
      </p>
      <section className="panel" id="original">
        <h2>1. Original AI reply</h2>
        <p>
          Genuine local model response · {r.model} ·{" "}
          {new Date(r.at).toISOString()}
        </p>
        <p>
          Question: <strong>{r.question}</strong>
        </p>
        <blockquote style={{ whiteSpace: "pre-wrap" }}>{r.original}</blockquote>
      </section>
      <section className="panel" id="conflict">
        <h2>2. Exact issue</h2>
        <blockquote>
          <mark>{d.conflict.span}</mark>
        </blockquote>
        <p>
          Confirmed fee conflict against {d.conflict.ruleId}. Other unsupported
          instructions remain unresolved.
        </p>
      </section>
      <section className="panel" id="source">
        <h2>3. Official evidence</h2>
        <blockquote>{s.excerpt}</blockquote>
        <a href={s.snapshot.url} target="_blank" rel="noopener noreferrer">
          Read the official Udyam reference
        </a>
        <p>
          Reviewed source snapshot: {s.snapshot.observedAt}. This recording is
          not a current live reachability check.
        </p>
      </section>
      <section className="panel" id="decision">
        <h2>4. Decision and limited guidance</h2>
        <Badge value={check.verdict} />{" "}
        <Badge value={d.limitedDelivery.status} />
        <p>{check.answer}</p>
        <p>{d.limitedDelivery.reason}</p>
        <ul>
          {d.limitedDelivery.unresolved.map((s: string) => (
            <li key={s}>{s}</li>
          ))}
        </ul>
        <p>
          <strong>
            This is not a successful repair of the complete response.
          </strong>
        </p>
      </section>
      <section className="panel" id="trace">
        <h2>5. Bounded trace</h2>
        <p>
          Original response analysis: <strong>{d.trace.classification}</strong>.
          Reasons: {d.trace.reasonCodes.join(", ")}.
        </p>
        <p>
          The oracle found a modeled starting route:{" "}
          {d.trace.oracle.witness?.join(", ") || "none"}. This does not resolve
          the other instructions.
        </p>
        <p>{d.trace.assumptions}</p>
        <Json
          data={{
            recording: r.decisionId,
            recordingRevision: r.appRevision,
            recheck: check,
            sourceSnapshot: s.snapshot,
            publication: d.publication,
            trace: d.trace,
          }}
          label="Provenance and complete archived trace"
        />
      </section>
      <p>
        <a className="button" href="/">
          Try the citizen app
        </a>{" "}
        <a href="/benchmarks">See measured evidence and pending metrics</a>
      </p>
    </>
  );
}
