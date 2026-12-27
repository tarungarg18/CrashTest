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
} from "./shared";

export function Guard({ citizen = false }: { citizen?: boolean }) {
  const [mode, setMode] = useState(citizen ? "assistant" : "external"),
    [text, setText] = useState(""),
    [internet, net] = useState(citizen ? "unknown" : "stable"),
    [language, lang] = useState("English");
  const [d, set] = useState<Row>(),
    [error, fail] = useState(""),
    [busy, loading] = useState(false);
  const { data: status } = useData("/api/status");
  const t = words(language);
  const [resources, update] = useState<Row>({});
  const assistant = mode === "assistant",
    control = mode === "control";
  useEffect(() => {
    if (citizen && location.hash.startsWith("#D-"))
      api("/decisions/" + location.hash.slice(1))
        .then((d) => {
          set(d);
          setText(d.question || "");
          net(d.context.internet);
          update(d.context);
          lang(d.context.language);
        })
        .catch(() => fail("This decision is unavailable."));
  }, []);
  const content = (
    <>
      <Title
        name={
          citizen
            ? t(
                "Prepare for your official registration",
                "उद्यम पंजीकरण की तैयारी करें",
                "Udyam registration ki taiyari karein",
              )
            : "Check and protect a real reply"
        }
        sub={
          citizen
            ? t(
                "Get practical next steps based on published Udyam guidance.",
                "हिंदी अनुवाद की स्वतंत्र समीक्षा बाकी है।",
                "Hinglish translation ka independent review baaki hai.",
              )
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
                  context: { ...resources, internet, language },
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
          <h2>
            {citizen
              ? t(
                  "Tell us what you need",
                  "अपना सवाल पूछें",
                  "Apna sawaal poochhein",
                )
              : "Input"}
          </h2>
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
              {assistant
                ? t("Your question", "आपका सवाल", "Aapka sawaal")
                : "Raw AI response"}
              <textarea
                required
                minLength={3}
                maxLength={assistant ? 700 : 4000}
                value={text}
                onChange={(e) => setText(e.target.value)}
                rows={citizen ? 3 : 5}
                placeholder={
                  assistant
                    ? t(
                        "How do I start Udyam registration?",
                        "क्या पंजीकरण के लिए शुल्क है?",
                        "Registration ki fee hai kya?",
                      )
                    : "Paste the reply to verify…"
                }
              />
            </label>
          )}
          <div className="fields">
            <label>
              {t("Internet access", "इंटरनेट की सुविधा", "Internet ki suvidha")}
              <select value={internet} onChange={(e) => net(e.target.value)}>
                {["stable", "limited", "none", "unknown"].map((v) => (
                  <option value={v} key={v}>
                    {t(
                      v[0].toUpperCase() + v.slice(1),
                      (
                        {
                          stable: "स्थिर",
                          limited: "सीमित",
                          none: "नहीं",
                          unknown: "पता नहीं",
                        } as Row
                      )[v],
                      (
                        {
                          stable: "Stable",
                          limited: "Limited",
                          none: "Nahi",
                          unknown: "Pata nahi",
                        } as Row
                      )[v],
                    )}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {t("Language", "भाषा", "Bhasha")}
              <select
                value={language}
                onChange={(e) => {
                  lang(e.target.value);
                  set(undefined);
                }}
              >
                <option>English</option>
                <option value="Hindi">हिंदी · review only</option>
                <option value="Hinglish">Hinglish · review only</option>
                <option value="other">Other · review only</option>
              </select>
            </label>
          </div>
          <details>
            <summary>
              {t("Optional resources", "उपलब्ध सुविधाएँ", "Resources batayein")}
            </summary>
            <div className="fields">
              {Object.entries({
                documents: t(
                  "Access to details",
                  "जानकारी उपलब्ध",
                  "Details hain",
                ),
                support: t("Confirmed help", "मदद तय है", "Help confirmed"),
                transport: t("Transport", "यातायात", "Transport"),
                printer: t("Printer", "प्रिंटर", "Printer"),
              }).map(([key, label]) => (
                <label key={key}>
                  {label}
                  <select
                    value={String(resources[key] ?? "")}
                    onChange={(e) =>
                      update({
                        ...resources,
                        [key]:
                          e.target.value === ""
                            ? null
                            : e.target.value === "true",
                      })
                    }
                  >
                    <option value="">
                      {t("Unknown", "पता नहीं", "Pata nahi")}
                    </option>
                    <option value="true">{t("Yes", "हाँ", "Haan")}</option>
                    <option value="false">{t("No", "नहीं", "Nahi")}</option>
                  </select>
                </label>
              ))}
              {Object.entries({
                moneyPaise: t("Budget (paise)", "बजट (पैसे)", "Budget (paise)"),
                timeMinutes: t(
                  "Time (minutes)",
                  "समय (मिनट)",
                  "Time (minutes)",
                ),
              }).map(([key, label]) => (
                <label key={key}>
                  {label}
                  <input
                    type="number"
                    min="0"
                    max={key === "moneyPaise" ? 100000000 : 10080}
                    placeholder="—"
                    value={resources[key] ?? ""}
                    onChange={(e) =>
                      update({
                        ...resources,
                        [key]:
                          e.target.value === "" ? null : Number(e.target.value),
                      })
                    }
                  />
                </label>
              ))}
            </div>
          </details>
          {status?.cloud && (
            <p className="warn">
              Cloud processing via OpenRouter · {status.model}. Use synthetic
              inputs only.
            </p>
          )}
          <p className="privacy">
            <LockKeyhole />
            {t(
              "Never enter Aadhaar, PAN, contact details, passwords or OTPs. Requests are saved for review.",
              "आधार, पैन, फ़ोन, पासवर्ड या ओटीपी न लिखें। सवाल सहेजे जाते हैं।",
              "Aadhaar, PAN, phone, password ya OTP na likhein. Sawaal save hote hain.",
            )}
          </p>
          <button
            disabled={busy || (assistant && status?.status !== "ready")}
            className="wide"
          >
            {busy
              ? "Checking guidance…"
              : citizen
                ? t("Get checked guidance", "सलाह जाँचें", "Salaah check karein")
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
          <h2>
            {citizen
              ? t("Your checked next steps", "आपके अगले कदम", "Aapke agle steps")
              : "Independent checks"}
          </h2>
          {busy ? (
            <p role="status">
              Waiting for the response and evidence checks. No unchecked advice
              will appear here.
            </p>
          ) : d ? (
            citizen ? (
              <Delivery key={d.decisionId} d={d} citizen />
            ) : (
              <>
                <h3>Original reply · unchecked</h3>
                <blockquote>{d.original || "No reply received."}</blockquote>
                <Checks d={d} />
                <h3>
                  {d.verdict === "REPAIRED"
                    ? "Corrected guidance"
                    : "Guidance returned"}
                </h3>
                <Delivery d={d} />
                <p>
                  <b>Revision check</b> ·{" "}
                  {d.recheck
                    ? d.verdict === "REPAIRED"
                      ? "Checked and delivered"
                      : "Revision did not clear the gate"
                    : "No revision checked"}
                </p>
                {d.recheck && (
                  <Json data={d.recheck} label="Revision check details" />
                )}
              </>
            )
          ) : (
            <div className="empty">
              {language === "Hindi" || language === "Hinglish" ? (
                <p>
                  {t(
                    "",
                    "सवाल भेजने पर यहाँ आधिकारिक स्रोत, सीमाएँ और डाउनलोड करने योग्य सूची मिलेगी।",
                    "Sawaal bhejne par yahaan official sources, limits aur download karne ke liye checklist milegi.",
                  )}
                </p>
              ) : (
                <>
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
                </>
              )}
            </div>
          )}
        </section>
      </div>
      {!citizen && d && (
        <details className="panel compare">
          <summary>Investigation metadata</summary>
          <small>
            {d.origin} · {d.model || "External text"} · {d.at}
          </small>
          <Json data={d.compiled?.spans} label="Inspect claim mapping" />
        </details>
      )}
    </>
  );
  if (!citizen) return content;
  return (
    <>
      <header className="public">
        <div>
          <Logo citizen />
          <Contrast language={language} />
          <a href="/live">
            Live Guard <ArrowRight />
          </a>
        </div>
      </header>
      <main
        lang={
          language === "Hindi"
            ? "hi"
            : language === "Hinglish"
              ? "hi-Latn"
              : "en"
        }
        className="citizen"
      >
        {content}
        <footer>
          {t(
            "Independent preparation tool. No government affiliation.",
            "यह स्वतंत्र तैयारी उपकरण है। यह सरकारी सेवा नहीं है।",
            "Yeh independent taiyari tool hai. Yeh sarkari seva nahi hai.",
          )}{" "}
          <a href="/workflows">
            {t("Sources and scope", "स्रोत और दायरा", "Sources aur scope")}
          </a>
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
