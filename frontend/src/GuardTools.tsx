import { Contrast, words } from "./inclusion";
import { useState, useEffect } from "react";
import {
  ArrowRight,
  ShieldCheck,
  LockKeyhole,
  FileCheck2,
  Globe2,
  ClipboardList,
  Download,
} from "lucide-react";
import {
  api,
  useData,
  Wait,
  CopyButton,
  Title,
  Logo,
  Checks,
  originLabel,
  Delivery,
  Badge,
  pretty,
  id,
  Json,
  type Row,
  download,
  Portal,
  sensitive,
  useDemo,
  OriginalReply,
} from "./shared";

export function Integrations() {
  const { data: status } = useData("/api/status");
  const [value, edit] = useState(() =>
    pretty({
      workflowId: "udyam-readiness",
      advice: "Udyam registration is free.",
      context: { internet: "limited" },
      requestId: id(),
    }),
  );
  const [result, set] = useState<Row>(),
    [err, fail] = useState(""),
    [busy, loading] = useState(false);
  const url = location.origin + "/v1/advice/check";
  const curl =
    "curl -X POST " +
    url +
    " -H 'X-Gate-Key: YOUR_INTEGRATION_SECRET'" +
    " -H 'Content-Type: application/json' --data-raw '" +
    value.replaceAll("'", "'\\''") +
    "'";
  const python =
    "import json, urllib.request\nreq=urllib.request.Request(" +
    JSON.stringify(url) +
    ",data=" +
    JSON.stringify(value) +
    ".encode(),headers={'Content-Type':'application/json','X-Gate-Key':'YOUR_INTEGRATION_SECRET'})\nprint(json.load(urllib.request.urlopen(req))['answer'])";
  return (
    <>
      <Title
        name="Connect an existing assistant"
        sub="Use the returned answer and surface every unknown."
      />
      <section className="panel">
        <code>POST /v1/advice/check</code>
        {status && (
          <>
            <p>
              {status.provider} · {status.status} · {status.model}
            </p>
            <Json data={status} label="Provider preflight and extractor" />
          </>
        )}
        <details>
          <summary>Inspect external examples</summary>
          <pre>{curl}</pre>
          <pre>{python}</pre>
        </details>
        <p>
          Protected jury clients must replace YOUR_INTEGRATION_SECRET with the
          separate server integration secret, never the provider key. Reuse a
          request ID only for an identical retry. Rate and spending limits apply
          to the shared workspace.
        </p>
        <div className="actions">
          <CopyButton text={curl} label="Copy curl · Bash" />
          <CopyButton text={python} label="Copy Python" />
        </div>
      </section>
      <div className="grid">
        <section className="panel">
          <label>
            Actual request
            <textarea
              rows={13}
              className="mono"
              value={value}
              onChange={(e) => edit(e.target.value)}
            />
          </label>
          <p>
            Only send non-sensitive text. This endpoint records external
            submissions.
          </p>
          <button
            disabled={busy}
            onClick={async () => {
              loading(true);
              fail("");
              set(undefined);
              try {
                let obj = JSON.parse(value);
                if (sensitive(obj.advice))
                  throw Error("Remove personal details.");
                set(await api("/v1/advice/check", obj));
              } catch (e: any) {
                fail(e.message);
              } finally {
                loading(false);
              }
            }}
          >
            {busy ? "Checking…" : "Send test"}
            <ArrowRight />
          </button>
        </section>
        <section className="panel">
          <h2>Actual response</h2>
          {result ? (
            <>
              <a href={"/evidence/" + result.decisionId}>Inspect decision</a>
              <pre>{pretty(result)}</pre>
            </>
          ) : (
            <p role="status">{err || "No request sent."}</p>
          )}
        </section>
      </div>
    </>
  );
}
export function Workflow() {
  const demo = useDemo();
  const { data: d, set, error } = useData("/sources");
  const [busy, loading] = useState(false),
    [err, fail] = useState("");
  if (!d) return <Wait error={error} />;
  return (
    <>
      <Title name="Workflow library" sub={d.goal}>
        <button
          disabled={busy || demo?.publicDemo}
          onClick={async () => {
            loading(true);
            try {
              set(await api("/sources/refresh", {}));
              fail("");
            } catch (e: any) {
              fail(e.message);
            } finally {
              loading(false);
            }
          }}
        >
          {demo?.publicDemo
            ? "Source refresh (operator only)"
            : busy
              ? "Checking…"
              : "Refresh sources"}
        </button>
      </Title>
      <section className="panel">
        <h2>Udyam readiness</h2>
        <details>
          <summary>Technical workflow provenance</summary>
          {d.version}
        </details>
        <div className="graph">
          {[
            "Question",
            "Official facts",
            "Resource checks",
            "Checked guidance",
          ].map((s) => (
            <b key={s}>{s}</b>
          ))}
        </div>
        <p>
          Only these two official pages are probed. Manual refresh is limited to
          once a minute. HTTP success records reachability only.
        </p>
        {err && <p role="alert">{err}</p>}
        {d.observations.map((r: Row) => (
          <article key={r.url}>
            <Badge value={r.state} />{" "}
            <a target="_blank" rel="noreferrer" href={r.url}>
              {r.url}
            </a>
            <p>
              {r.mode} · HTTP {r.status || "unavailable"} · {r.observedAt}
            </p>
            <code>{r.sha256}</code>
          </article>
        ))}
      </section>
      <section className="panel">
        <h2>Reviewed source rules</h2>
        {d.rules.map((r: Row) => (
          <article key={r.ruleId}>
            <h3>
              {r.ruleId} · {r.title}
            </h3>
            {r.citations.map((c: Row, i: number) => (
              <blockquote key={i}>
                {c.excerpt}{" "}
                <a
                  href={d.snapshots[c.sourceId].url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {c.sourceId} ↗
                </a>
              </blockquote>
            ))}
          </article>
        ))}
        <Json data={d.snapshots} label="Reviewed snapshot hashes" />
      </section>
    </>
  );
}
export function Evidence({ caseId }: { caseId: string }) {
  const [replay, show] = useState("");
  const { data: d, error } = useData("/decisions/" + caseId);
  if (!d) return <Wait error={error} />;
  return (
    <>
      <Title name="Decision evidence" sub={d.decisionId + " · " + d.origin}>
        <button onClick={() => download(caseId + ".json", pretty(d))}>
          <Download />
          Export JSON
        </button>
      </Title>
      <p className="finding">
        <strong>{originLabel(d)}</strong>
      </p>
      <div className="grid">
        <section className="panel">
          <h2>Original · unchecked</h2>
          <small>
            {d.at} · {d.model || d.origin} · {d.ruleVersion}
          </small>
          {d.modeled && (
            <div>
              <button
                className="secondary"
                onClick={async () => {
                  try {
                    const r = await api("/cases/" + caseId + "/replay", {});
                    show(
                      r.matches
                        ? "Trace matches"
                        : "Trace mismatch or unavailable",
                    );
                  } catch (e: any) {
                    show(e.message);
                  }
                }}
              >
                Replay trace
              </button>
              <p role="status">{replay}</p>
            </div>
          )}
          <p>{d.question}</p>
          <OriginalReply d={d} />
          <Json data={d.context} label="Scenario" />
          <Json data={d.calls} label="Provider requests and outputs" />
        </section>
        <section className="panel">
          <h2>Checked delivery</h2>
          <Badge value={d.verdict} />
          <p>{d.answer}</p>
          {d.unknowns.map((u: string) => (
            <p key={u}>{u}</p>
          ))}
          {!d.scopeBlocked && <Portal />}
        </section>
      </div>
      <section className="panel">
        <h2>Independent checks</h2>
        <Checks d={d} />
        {d.revised && <Json label="Recompiled revision" data={d.recheck} />}
        {d.modeled && (
          <>
            <h3>Modeled preparation only</h3>
            <Badge value={d.modeled.classification} />
            <p>{d.modeled.assumptions}</p>
            <Json label="Trace and oracle witness" data={d.modeled} />
          </>
        )}
        <div className="actions">
          <a href={"/repair/" + caseId}>Repair and regression</a>
          {d.experiment && (
            <a href={"/runs/" + d.experiment.runId + "?case=" + caseId}>
              Inspect trace
            </a>
          )}
        </div>
        <Json data={d} />
      </section>
    </>
  );
}
