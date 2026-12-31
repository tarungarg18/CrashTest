import { Contrast, words } from "./inclusion";
import { useState, useEffect } from "react";
import { useVerification, Processing } from "./verification";
import { Skeleton, notify } from "./experience";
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
  SessionControl,
  OriginalReply,
  useDemo,
  DemoQuestion,
} from "./shared";

export function Guard({ citizen = false }: { citizen?: boolean }) {
  const demo = useDemo();
  const [mode, setMode] = useState(citizen ? "assistant" : "external"),
    [text, setText] = useState(""),
    [internet, net] = useState(citizen ? "unknown" : "stable"),
    [language, lang] = useState("English");
  const [d, set] = useState<Row>(),
    [error, fail] = useState(""),
    [busy, loading] = useState(false);
  const {
    data: status,
    error: statusError,
    load: retryStatus,
  } = useData("/api/status");
  const t = words(language);
  useEffect(() => {
    if (demo?.publicDemo) {
      if (mode === "external") setMode("assistant");
      if (!demo.questions.includes(text)) setText(demo.questions[0]);
    }
  }, [demo, mode]);
  const [resources, update] = useState<Row>({});
  const process = useVerification(
    citizen ? "citizen-job" : "guard-job",
    (res) => {
      set(res);
      if (citizen) history.replaceState(null, "", "#" + res.decisionId);
    },
  );
  const assistant = mode === "assistant",
    control = mode === "control";
  useEffect(() => {
    if (citizen && location.hash.startsWith("#D-"))
      api("/decisions/" + location.hash.slice(1))
        .then((d) => {
          set(d);
          setText(d.question || "");
          net((d.declaredContext || d.context).internet);
          update(d.declaredContext || d.context);
          lang(d.context.language);
        })
        .catch(() => fail("This decision is unavailable."));
  }, []);
  const content = (
    <>
      <p>
        <a href="/demo">
          See a genuine recorded failure, official evidence and trace
        </a>
      </p>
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
              await process.start(
                control
                  ? "/v1/jobs/control"
                  : assistant
                    ? "/v1/jobs/respond"
                    : "/v1/jobs/check",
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
                {!demo?.publicDemo && (
                  <option value="external">Paste an external reply</option>
                )}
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
              {demo?.publicDemo ? (
                <>
                  <p>
                    Public demo: synthetic examples only. Your temporary history
                    is private to this browser session and may disappear after
                    restart.
                  </p>
                  <DemoQuestion value={text} change={setText} />
                </>
              ) : (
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
              )}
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
                moneyPaise: t(
                  "Budget (rupees)",
                  "बजट (रुपये)",
                  "Budget (rupees)",
                ),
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
                    max={key === "moneyPaise" ? 1000000 : 10080}
                    step={key === "moneyPaise" ? "0.01" : "1"}
                    placeholder="—"
                    value={
                      resources[key] == null
                        ? ""
                        : key === "moneyPaise"
                          ? resources[key] / 100
                          : resources[key]
                    }
                    onChange={(e) =>
                      update({
                        ...resources,
                        [key]:
                          e.target.value === ""
                            ? null
                            : key === "moneyPaise"
                              ? Math.round(Number(e.target.value) * 100)
                              : Number(e.target.value),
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
            aria-busy={busy || process.busy}
            disabled={
              busy || process.busy || (assistant && status?.status !== "ready")
            }
            className="wide"
          >
            {(busy || process.busy) && (
              <span className="spinner" aria-hidden="true" />
            )}
            {busy || process.busy
              ? "Checking guidance…"
              : citizen
                ? t("Get checked guidance", "सलाह जाँचें", "Salaah check karein")
                : "Run checks"}
            <ArrowRight />
          </button>
          {assistant && status && status.status !== "ready" && (
            <p role="alert" className="warn">
              {demo?.publicDemo ? (
                <>
                  AI is currently unavailable: {status.status}. Please try later
                  or ask the operator to check OpenRouter credits, key
                  permissions and the independent key spending cap.
                  {status.readiness?.operatorAction && (
                    <>
                      <br />
                      <strong>Operator action: </strong>
                      {status.readiness.operatorAction}{" "}
                      <small>({status.readiness.code})</small>
                    </>
                  )}
                  <br />
                  <button
                    type="button"
                    className="secondary"
                    onClick={retryStatus}
                  >
                    Retry status
                  </button>{" "}
                  <a href="/demo">View the recorded example</a>
                </>
              ) : (
                <>
                  Model {status.status}. Start the provider and refresh.{" "}
                  <a href="/live">Check pasted advice</a>
                </>
              )}
            </p>
          )}
          {assistant && statusError && (
            <div role="alert" className="warn">
              {statusError}
              <button type="button" onClick={retryStatus}>
                Retry connection
              </button>
            </div>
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
              ? d?.delivery?.status === "WITHHELD"
                ? t(
                    "Your review summary",
                    "आपकी समीक्षा का सारांश",
                    "Aapka review summary",
                  )
                : d?.delivery?.status === "PARTIAL"
                  ? t(
                      "Limited checked information",
                      "सीमित जाँची गई जानकारी",
                      "Limited checked jaankari",
                    )
                  : t(
                      "Your checked next steps",
                      "आपके अगले कदम",
                      "Aapke agle steps",
                    )
              : "Independent checks"}
          </h2>
          {busy || process.busy ? (
            <Processing state={process} />
          ) : d ? (
            citizen ? (
              <Delivery key={d.decisionId} d={d} citizen />
            ) : (
              <>
                <h3>Investigation summary</h3>
                <p>
                  {originLabel(d.origin)} · Whole reply: {d.verdict} · Delivery:{" "}
                  {d.delivery?.status || "Unrecorded"}. Exact conflicts are
                  highlighted below.
                </p>
                <h3>Original reply · unchecked</h3>
                <OriginalReply d={d} />
                {d.findings
                  .filter((f: Row) => f.status === "CONFLICT")
                  .map((f: Row) => (
                    <section className="finding" key={f.start + f.ruleId}>
                      <h4>{f.ruleId} · Source-linked conflict</h4>
                      <p>{f.span}</p>
                      <p>
                        {d.evidence.find((e: Row) => e.ruleId === f.ruleId)
                          ?.excerpt || "Inspect the official evidence below."}
                      </p>
                    </section>
                  ))}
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
                <details>
                  <summary>All claims and official source evidence</summary>
                  <Checks d={d} />
                </details>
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
          {!process.busy &&
            (process.error ||
              (process.job && process.job.status !== "complete")) && (
              <Processing state={process} />
            )}
          {process.job?.status === "complete" && (
            <Json data={process.job.events} label="Processing stages" />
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
          <SessionControl />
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
