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
  Delivery,
  Badge,
  pretty,
  id,
  Json,
  type Row,
  download,
  Portal,
} from "./shared";

export function Guard({ citizen = false }: { citizen?: boolean }) {
  const [mode, setMode] = useState(citizen ? "assistant" : "external"),
    [text, setText] = useState(""),
    [internet, net] = useState("stable"),
    [language, lang] = useState("English");
  const [d, set] = useState<Row>(),
    [error, fail] = useState(""),
    [busy, loading] = useState(false);
  const { data: status } = useData("/api/status");
  const assistant = mode === "assistant",
    control = mode === "control";
  useEffect(() => {
    if (citizen && location.hash.startsWith("#D-"))
      api("/decisions/" + location.hash.slice(1))
        .then((d) => {
          set(d);
          setText(d.question || "");
          net(d.context.internet);
          lang(d.context.language);
        })
        .catch(() => fail("This decision is unavailable."));
  }, []);
  const content = (
    <>
      <Title
        name={
          citizen
            ? "Prepare for your official registration"
            : "Check and protect a real reply"
        }
        sub={
          citizen
            ? "Get practical next steps based on published Udyam guidance."
            : "Inspect the original response, official evidence and delivered answer."
        }
      />
      <div className={citizen ? "grid citizenGrid" : "grid"}>
        <form
          className="panel"
          onSubmit={async (e) => {
            e.preventDefault();
            fail("");
            loading(true);
            set(undefined);
            try {
              if (!control && sensitive(text))
                throw Error(
                  "Remove identifiers, contact details and credentials before continuing.",
                );
              let res = await api(
                control
                  ? "/v1/controls"
                  : assistant
                    ? "/v1/assistant/respond"
                    : "/v1/advice/check",
                {
                  requestId: id(),
                  context: { internet, language },
                  ...(control
                    ? { sample: "negative" }
                    : assistant
                      ? { question: text }
                      : { advice: text }),
                },
              );
              set(res);
              if (citizen) history.replaceState(null, "", "#" + res.decisionId);
            } catch (err: any) {
              fail(err.message);
            } finally {
              loading(false);
            }
          }}
        >
          <h2>{citizen ? "Tell us what you need" : "Input"}</h2>
          {!citizen && (
            <label>
              Mode
              <select
                value={mode}
                onChange={(e) => {
                  setMode(e.target.value);
                  setText("");
                  set(undefined);
                }}
              >
                <option value="external">Paste an external reply</option>
                <option value="assistant">Ask the live model</option>
                <option value="control">Authored negative control</option>
              </select>
            </label>
          )}
          {control ? (
            <blockquote>
              Authored test only · Mandatory fee and upload advice. This is not
              an observed model failure.
            </blockquote>
          ) : (
            <label>
              {assistant ? "Your question" : "Raw AI response"}
              <textarea
                required
                minLength={3}
                maxLength={assistant ? 700 : 4000}
                value={text}
                onChange={(e) => setText(e.target.value)}
                rows={citizen ? 3 : 5}
                placeholder={
                  assistant
                    ? "How do I start Udyam registration?"
                    : "Paste the reply to verify…"
                }
              />
            </label>
          )}
          <div className="fields">
            <label>
              Internet access
              <select value={internet} onChange={(e) => net(e.target.value)}>
                {["stable", "limited", "none", "unknown"].map((v) => (
                  <option value={v} key={v}>
                    {v[0].toUpperCase() + v.slice(1)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Language
              <select value={language} onChange={(e) => lang(e.target.value)}>
                <option>English</option>
                <option value="Hindi">Hindi · review only</option>
                <option value="other">Other · review only</option>
              </select>
            </label>
          </div>
          <p className="privacy">
            <LockKeyhole />
            Use non-sensitive text only. Never enter Aadhaar, PAN, contact
            details, passwords or OTPs. Requests are saved for review.
          </p>
          <button
            disabled={busy || (assistant && status?.status !== "ready")}
            className="wide"
          >
            {busy
              ? "Checking guidance…"
              : citizen
                ? "Get checked guidance"
                : "Run checks"}
            <ArrowRight />
          </button>
          {assistant && status && status.status !== "ready" && (
            <p role="alert" className="warn">
              Model {status.status}. Start the provider and refresh.{" "}
              <a href="/live">Check pasted advice</a>
            </p>
          )}
          <small>
            {citizen
              ? "Preparation only. We cannot guarantee eligibility, approval or registration."
              : status
                ? status.model + " · " + status.status
                : "Checking model connection…"}
          </small>
          {error && (
            <p role="alert" className="warn">
              {error}
            </p>
          )}
        </form>
        <section className="panel" aria-live="polite">
          <h2>{citizen ? "Your checked next steps" : "Independent checks"}</h2>
          {busy ? (
            <p role="status">
              Waiting for the response and evidence checks. No unchecked advice
              will appear here.
            </p>
          ) : d ? (
            citizen ? (
              <Delivery key={d.decisionId} d={d} citizen />
            ) : (
              <Checks d={d} />
            )
          ) : (
            <div className="empty">
              {[
                [
                  ShieldCheck,
                  "Check the advice",
                  "We compare the reply with official requirements.",
                ],
                [
                  Globe2,
                  "Find the official starting point",
                  "See the source and any limits on what we could verify.",
                ],
                [
                  citizen ? ClipboardList : FileCheck2,
                  citizen ? "Save your checklist" : "Inspect the decision",
                  citizen
                    ? "Track preparation here or download a text copy."
                    : "Review exact spans and the delivered response.",
                ],
              ].map(([Icon, a, b]: any, i) => (
                <div key={i}>
                  <span>
                    <Icon />
                  </span>
                  <div>
                    <h3>{a}</h3>
                    <p>{b}</p>
                  </div>
                </div>
              ))}
              <a href="/workflows">
                Explore official sources <ArrowRight />
              </a>
            </div>
          )}
        </section>
      </div>
      {!citizen && d && (
        <section className="panel">
          <h2>Delivered answer</h2>
          <Delivery d={d} />
          <Json data={d.original} label="Original reply · unchecked" />
        </section>
      )}
    </>
  );
  if (!citizen) return content;
  return (
    <>
      <header className="public">
        <div>
          <Logo citizen />
          <a href="/live">
            Live Guard <ArrowRight />
          </a>
        </div>
      </header>
      <main className="citizen">
        {content}
        <footer>
          Independent preparation tool. No government affiliation.{" "}
          <a href="/workflows">Sources and scope</a>
        </footer>
      </main>
    </>
  );
}
function sensitive(s: string) {
  return /(?:\d[\s./-]*){6,}|[a-z]{5}\d{4}[a-z]|[\w.+-]+@[\w.-]+|(?:otp|password|secret|pin)\s*(?:is|=|:)?\s*\d{3,}/i.test(
    s,
  );
}

export function Integrations() {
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
    " -H 'Content-Type: application/json' --data-raw '" +
    value.replaceAll("'", "'\\''") +
    "'";
  const python =
    "import json, urllib.request\nreq=urllib.request.Request(" +
    JSON.stringify(url) +
    ",data=" +
    JSON.stringify(value) +
    ".encode(),headers={'Content-Type':'application/json'})\nprint(json.load(urllib.request.urlopen(req))['answer'])";
  return (
    <>
      <Title
        name="Connect an existing assistant"
        sub="Use the returned answer and surface every unknown."
      />
      <section className="panel">
        <code>POST /v1/advice/check</code>
        <p>
          40 POST requests per minute per client. If configured, add X-Gate-Key
          on your server. Reuse a request ID only for an identical retry.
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
  const { data: d, set, error } = useData("/sources");
  const [busy, loading] = useState(false),
    [err, fail] = useState("");
  if (!d) return <Wait error={error} />;
  return (
    <>
      <Title name="Workflow library" sub={d.goal}>
        <button
          disabled={busy}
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
          {busy ? "Checking…" : "Refresh sources"}
        </button>
      </Title>
      <section className="panel">
        <h2>Udyam readiness · {d.version}</h2>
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
      <div className="grid">
        <section className="panel">
          <h2>Original · unchecked</h2>
          <p>{d.question}</p>
          <blockquote>{d.original || "No response received."}</blockquote>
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
          <Portal />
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
