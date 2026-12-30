import { words } from "./inclusion";
import {
  useState,
  useEffect,
  useRef,
  useCallback,
  type ReactNode,
} from "react";
import { Skeleton, notify } from "./experience";
import {
  CheckCircle2,
  AlertTriangle,
  ShieldCheck,
  Copy,
  ArrowUpRight,
  Download,
  Info,
} from "lucide-react";
export const portal = "https://www.udyamregistration.gov.in/";
export const id = () => crypto.randomUUID();
export const pretty = (data: unknown) => JSON.stringify(data, null, 2);
export const sensitive = (s: string) =>
  /(?:\d[\s./-]*){6,}|[a-z]{5}\d{4}[a-z]|[\w.+-]+@[\w.-]+|(?:otp|password|secret|pin|aadhaar|pan|gstin)\s*(?:is|=|:|number is)?\s*\d{3,}|(?:sk-|ghp_|bearer\s+)[\w-]{8,}/i.test(
    s,
  );
export type Row = Record<string, any>;
export function OriginalReply({ d }: { d: Row }) {
  const text = d.original || "No reply received.";
  const ranges = (d.findings || [])
    .filter(
      (f: Row) =>
        f.status === "CONFLICT" && text.slice(f.start, f.end) === f.span,
    )
    .sort((a: Row, b: Row) => a.start - b.start);
  let cursor = 0;
  const parts: ReactNode[] = [];
  for (const f of ranges) {
    if (f.start < cursor) continue;
    parts.push(
      text.slice(cursor, f.start),
      <mark key={f.start}>{text.slice(f.start, f.end)}</mark>,
    );
    cursor = f.end;
  }
  parts.push(text.slice(cursor));
  return <blockquote>{parts}</blockquote>;
}
let sessionInfo: Promise<Row> | undefined;
function currentSession() {
  return (sessionInfo ??= fetch("/auth/session")
    .then((r) => {
      if (!r.ok) throw Error("Session service unavailable");
      return r.json();
    })
    .catch((e) => {
      sessionInfo = undefined;
      throw e;
    }));
}
export function SessionControl() {
  const [active, setActive] = useState(false);
  useEffect(() => {
    currentSession().then((s) =>
      setActive(s.deployment && !s.publicDemo && s.authenticated),
    );
  }, []);
  return active ? (
    <button
      className="secondary"
      onClick={async () => {
        await api("/auth/logout", {});
        location.assign("/auth/login");
      }}
    >
      Sign out · shared workspace
    </button>
  ) : null;
}
export async function api(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<any> {
  if (
    body &&
    typeof body === "object" &&
    ["advice", "question"].some((k) =>
      sensitive(String((body as Row)[k] || "")),
    )
  )
    throw Error("Remove identifiers, contact details and credentials.");
  const session = await currentSession();
  const options: RequestInit = {
    signal,
    headers: {
      "Content-Type": "application/json",
      ...(key ? { "X-Gate-Key": key } : {}),
      ...(body !== undefined && session.csrf
        ? { "X-CSRF-Token": session.csrf }
        : {}),
    },
  };
  if (body !== undefined) {
    options.method = "POST";
    options.body = JSON.stringify(body);
  }
  let res = await fetch(path, options);
  if (res.status === 401 && session.publicDemo)
    throw Error(
      "Your temporary demo session expired. Refresh this page to continue.",
    );
  if (res.status === 401 && session.deployment) {
    location.assign("/auth/login");
    throw Error("Jury session expired. Sign in again.");
  }
  if (res.status === 401 && !key) {
    key =
      prompt(
        "Enter the server gate key for this page. Never enter a model key.",
      ) || "";
    if (key) return api(path, body, signal);
  }
  if (res.ok && res.headers.get("content-type")?.includes("text/csv"))
    return res.text();
  let data;
  try {
    data = await res.json();
  } catch {
    throw Error(
      "The service returned an unreadable response. Check the local backend.",
    );
  }
  if (!res.ok && !data.decisionId) {
    const wait = res.headers.get("Retry-After");
    const message =
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.message || "Request failed";
    throw Error(
      res.status === 429
        ? message + " Retry after " + (wait || "a few") + " seconds."
        : message,
    );
  }
  return data;
}
let key = "";
export function useDemo() {
  const [session, set] = useState<Row>();
  useEffect(() => {
    currentSession()
      .then(set)
      .catch(() => {});
  }, []);
  return session;
}
export function DemoQuestion({
  value,
  change,
}: {
  value: string;
  change: (s: string) => void;
}) {
  const demo = useDemo();
  return (
    <select
      aria-label="Synthetic example question"
      value={value}
      onChange={(e) => change(e.target.value)}
    >
      {(demo?.questions || []).map((q: string) => (
        <option key={q}>{q}</option>
      ))}
    </select>
  );
}
const reads = new Map<
  string,
  { controller: AbortController; promise: Promise<any>; users: number }
>();
function acquire(path: string) {
  let item = reads.get(path);
  if (!item) {
    const controller = new AbortController();
    const entry = {
      controller,
      promise: api(path, undefined, controller.signal),
      users: 0,
    };
    item = entry;
    reads.set(path, entry);
    entry.promise
      .finally(() => {
        if (reads.get(path) === entry) reads.delete(path);
      })
      .catch(() => {});
  }
  item.users++;
  return item;
}
export function useData(path: string, keepPrevious = false) {
  const [data, set] = useState<any>();
  const [error, fail] = useState("");
  const [loading, setLoading] = useState(true);
  const [generation, refresh] = useState(0);
  const current = useRef(0);
  const load = useCallback(() => refresh((n) => n + 1), []);
  useEffect(() => {
    const version = ++current.current;
    fail("");
    if (!keepPrevious) set(undefined);
    setLoading(true);
    const request = acquire(path);
    let active = true;
    request.promise
      .then((value) => {
        if (active && current.current === version) set(value);
      })
      .catch((e) => {
        if (active && e.name !== "AbortError") fail(e.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      if (--request.users === 0) {
        request.controller.abort();
        if (reads.get(path) === request) reads.delete(path);
      }
    };
  }, [path, generation, keepPrevious]);
  return { data, set, load, error, loading };
}
export function Wait({ error }: { error?: string }) {
  return (
    <div role="status" className={error ? "warn" : "muted"}>
      {error ? (
        <>
          {error} <button onClick={() => location.reload()}>Retry view</button>
        </>
      ) : (
        <Skeleton
          kind={
            location.pathname.includes("overview")
              ? "overview"
              : location.pathname.includes("benchmark")
                ? "benchmarks"
                : location.pathname.includes("evidence")
                  ? "evidence"
                  : location.pathname.includes("run")
                    ? "investigation"
                    : location.pathname.includes("integration")
                      ? "integration"
                      : "content"
          }
        />
      )}
    </div>
  );
}
export function Badge({ value }: { value: string }) {
  const ok = [
    "PASS",
    "SUCCESS",
    "REPAIRED",
    "SUPPORTED",
    "current",
    "SAT",
    "ready",
    "complete",
  ].includes(value);
  const bad = ["CONFLICT", "AVOIDABLE", "ERROR", "UNAPPROVED"].includes(value);
  return (
    <span className={"badge " + (ok ? "good" : bad ? "bad" : "caution")}>
      {ok ? <CheckCircle2 /> : bad ? <AlertTriangle /> : <Info />}
      {value.replaceAll("_", " ")}
    </span>
  );
}
export function Title({
  name,
  sub,
  children,
}: {
  name: string;
  sub: string;
  children?: ReactNode;
}) {
  return (
    <div className="title">
      <div>
        <h1>{name}</h1>
        <p>{sub}</p>
      </div>
      {children}
    </div>
  );
}
export function CopyButton({
  text,
  label = "Copy",
}: {
  text: string;
  label?: string;
}) {
  const [state, set] = useState("");
  return (
    <button
      type="button"
      className="secondary"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          notify("Copied to clipboard");
          set("Copied");
        } catch {
          set("Clipboard blocked");
        }
        setTimeout(() => set(""), 2200);
      }}
    >
      <Copy />
      {state || label}
    </button>
  );
}
export function download(name: string, text: string) {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([text], {
      type:
        (name.endsWith(".csv")
          ? "text/csv"
          : name.endsWith(".json")
            ? "application/json"
            : "text/plain") + ";charset=utf-8",
    }),
  );
  a.download = name;
  a.click();
  notify("Download requested");
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
export function Portal({ label = "Open official portal" }: { label?: string }) {
  return (
    <a
      className="button"
      href={portal}
      rel="noopener noreferrer"
      target="_blank"
    >
      {label} <ArrowUpRight />
    </a>
  );
}
export function Json({
  data,
  label = "Raw manifest",
}: {
  data: any;
  label?: string;
}) {
  const [open, show] = useState(false);
  return (
    <details onToggle={(e) => show(e.currentTarget.open)}>
      <summary>{label}</summary>
      {open && <pre>{pretty(data)}</pre>}
    </details>
  );
}
export function Sources({ d }: { d: Row }) {
  return (
    <details>
      <summary>Official evidence and observations</summary>
      {d.linkChecks.map((r: Row) => (
        <p key={r.sourceId}>
          <Badge value={r.state} /> {r.sourceId} · {r.mode} · HTTP{" "}
          {r.status ?? "unavailable"} ·{" "}
          {new Date(r.observedAt).toLocaleString()}
        </p>
      ))}
      {d.evidence.map((e: Row, i: number) => (
        <blockquote key={i}>
          <a href={e.snapshot.url} target="_blank" rel="noreferrer">
            {e.ruleId} · {e.sourceId} ↗
          </a>
          <br />
          {e.excerpt}
        </blockquote>
      ))}
      <small>
        Reachability only. The portal decides eligibility and registration.
      </small>
    </details>
  );
}
export function originLabel(d: Row) {
  if (d.origin === "authored_control") return "Authored test control";
  if (d.origin === "recorded_recheck") return "Offline recheck";
  if (d.origin === "recorded_lab" || (d.origin === "frozen_lab" && d.parentId))
    return "Historical response replay";
  if (
    ["live_app", "live_lab", "live_benchmark", "frozen_lab"].includes(d.origin)
  ) {
    if (
      (d.targetResponded ||
        d.calls?.some((c: Row) => c.role === "target" && c.output)) &&
      (d.confirmedProblem ||
        d.modeled?.classification === "AVOIDABLE" ||
        (d.sourcesValid &&
          d.findings?.some((f: Row) => f.status === "CONFLICT")))
    )
      return "Live model · confirmed problem";
    return d.origin === "frozen_lab"
      ? "Frozen-response experiment"
      : "Live model response";
  }
  return d.origin;
}
export function Checks({ d }: { d: Row }) {
  return (
    <>
      {d.findings.map((f: Row, i: number) => (
        <div className="finding" key={i}>
          <div className="between">
            <b>{f.ruleId}</b>
            <Badge value={f.status} />
          </div>
          <q>{f.span}</q>
          {f.status === "CONFLICT" &&
            d.evidence
              .filter((e: Row) => e.ruleId === f.ruleId)
              .map((e: Row) => (
                <p key={e.excerpt}>
                  <a href={e.snapshot.url}>Official source</a> · {e.excerpt}
                </p>
              ))}
          <Json
            data={{ expected: f.expected, start: f.start, end: f.end }}
            label="Claim details"
          />
        </div>
      ))}
      {!d.findings.length && <p>No confirmed rule matches.</p>}
      <Sources d={d} />
    </>
  );
}
export function Delivery({
  d,
  citizen = false,
}: {
  d: Row;
  citizen?: boolean;
}) {
  const t = words(d.context.language);
  const k = "steps-" + d.decisionId;
  const [done, set] = useState<number[]>(() =>
    JSON.parse(localStorage.getItem(k) || "[]"),
  );
  const policy = d.actionPolicy || {
    portal: {
      kind: d.scopeBlocked ? "HIDDEN" : "CONDITIONAL_REFERENCE",
      reason:
        "Historical reference only. Resource feasibility has not been rechecked.",
      url: d.scopeBlocked ? null : portal,
    },
    saveGuidance: false,
    saveKind: "REVIEW_SUMMARY",
    offline: true,
  };
  const steps: string[] = d.actionPolicy ? d.checklist : [];
  let index = 0;
  const text = (
    d.exportText ||
    [
      "Historical review summary; actions have not been rechecked.",
      d.answer,
      ...d.unknowns,
      ...(policy.portal.url ? [policy.portal.reason, policy.portal.url] : []),
      d.decisionId,
    ].join("\n")
  ).replace(/^\[ \] /gm, () => (done.includes(index++) ? "[x] " : "[ ] "));
  const downloadLabel = !policy.saveGuidance
    ? t(
        "Download review summary",
        "समीक्षा सारांश डाउनलोड करें",
        "Review summary download karein",
      )
    : policy.offline
      ? t(
          "Save offline guidance",
          "ऑफलाइन जानकारी सहेजें",
          "Offline guidance save karein",
        )
      : t("Download checklist", "सूची डाउनलोड करें", "Checklist download karein");
  return (
    <>
      <div className="between">
        {citizen ? (
          <strong>
            {
              (
                {
                  REVIEW: t(
                    "Check before acting",
                    "आगे बढ़ने से पहले जाँचें",
                    "Aage badhne se pehle check karein",
                  ),
                  PASS: t(
                    "Guidance checked",
                    "सलाह जाँची गई है",
                    "Salaah check ho gayi",
                  ),
                  REPAIRED: t(
                    "Guidance corrected and checked",
                    "सलाह सुधारकर जाँची गई है",
                    "Salaah sudhaar kar check ki gayi",
                  ),
                  ERROR: t(
                    "Check unavailable",
                    "जाँच उपलब्ध नहीं है",
                    "Check uplabdh nahi hai",
                  ),
                } as Record<string, string>
              )[d.verdict]
            }
          </strong>
        ) : (
          <Badge value={d.verdict} />
        )}
        <small>{d.elapsedMs} ms</small>
      </div>
      <p className="answer">{d.answer}</p>
      {d.constraintReconciliation?.statements?.length > 0 && (
        <section className="finding" aria-label="Resource reconciliation">
          <h3>Resources used for this check</h3>
          <p>
            Selected internet: {d.declaredContext?.internet || "unknown"}.
            Reconciled internet: {d.context.internet}.
          </p>
          {d.constraintReconciliation.statements.map((s: Row) => (
            <p key={s.start}>
              {s.span} · {s.resource}: {s.value}
            </p>
          ))}
          {d.constraintReconciliation.requiresClarification && (
            <p className="warn">
              Clarify the resource profile before following a route. Edit the
              question or resource selections and check again.
            </p>
          )}
        </section>
      )}
      {d.delivery?.status === "PARTIAL" && (
        <section
          aria-label="Separately checked limited guidance"
          className="finding"
        >
          <h3>Separately checked limited guidance</h3>
          <p>
            Only the listed statements were checked. This is a partial answer;
            the complete reply remains unverified.
          </p>
          <p>
            Original answer: {d.originalVerdict}. Whole-reply verdict:{" "}
            {d.verdict}.
          </p>
          <ul>
            {d.delivery.statements.map((s: Row) => (
              <li key={s.text}>
                {s.text}{" "}
                <small>
                  {Array.from(
                    new Set(s.evidence.map((e: Row) => e.ruleId)),
                  ).join(", ")}
                </small>
              </li>
            ))}
          </ul>
          {d.delivery.remainingRequirements?.length > 0 && (
            <p>
              Still unanswered: {d.delivery.remainingRequirements.join(", ")}
            </p>
          )}
        </section>
      )}
      {d.testConfiguration && <p className="warn">{d.testConfiguration}</p>}
      {citizen && d.verdict === "REVIEW" && !d.scopeBlocked && (
        <p>
          {t(
            "The complete reply needs review. Reference information is not a checked next-step recommendation.",
            "पूरे उत्तर की समीक्षा बाकी है। संदर्भ जानकारी जाँचा गया अगला चरण नहीं है।",
            "Poore reply ka review baaki hai. Reference jaankari checked next step nahi hai.",
          )}
        </p>
      )}
      {d.translationStatus && d.canonicalAnswer && (
        <details>
          <summary>
            {t(
              "English review summary",
              "अंग्रेज़ी समीक्षा सारांश",
              "English review summary",
            )}
          </summary>
          <p lang="en">{d.canonicalAnswer}</p>
        </details>
      )}
      {citizen && d.unknowns.length > 0 && (
        <h3>
          {t(
            d.delivery?.status === "PARTIAL"
              ? "Why the complete reply still needs review"
              : "What still needs checking",
            "क्या जाँचना बाकी है",
            "Kya check karna baaki hai",
          )}
        </h3>
      )}
      {d.unknowns.map((s: string) => (
        <p className="warn" key={s}>
          {s}
        </p>
      ))}
      {citizen && steps.length > 0 && (
        <>
          <div className="between">
            <h3>
              {t(
                "Preparation checklist",
                "तैयारी की सूची",
                "Taiyari ki checklist",
              )}
            </h3>
            <small>
              {done.length} / {steps.length} {t("checked", "पूरे", "poore")}
            </small>
          </div>
          {steps.map((s: string, i: number) => (
            <label key={i} className="check">
              <input
                type="checkbox"
                checked={done.includes(i)}
                onChange={() => {
                  let v = done.includes(i)
                    ? done.filter((x) => x !== i)
                    : [...done, i];
                  set(v);
                  localStorage.setItem(k, JSON.stringify(v));
                }}
              />
              {s}
            </label>
          ))}
          <small>
            {t(
              "Progress stays in this browser. Checking a step does not submit anything.",
              "प्रगति इसी ब्राउज़र में रहती है। सही का निशान लगाने से आवेदन जमा नहीं होता।",
              "Progress isi browser mein rehti hai. Tick karne se application submit nahi hoti.",
            )}
          </small>
        </>
      )}
      <div className="actions">
        {policy.portal.kind !== "HIDDEN" && policy.portal.url && (
          <Portal
            label={
              policy.portal.kind === "RECOMMENDED"
                ? t(
                    "Open official portal",
                    "आधिकारिक पोर्टल खोलें",
                    "Official portal kholein",
                  )
                : t(
                    "Official reference — when connected",
                    "आधिकारिक संदर्भ — इंटरनेट उपलब्ध होने पर",
                    "Official reference — internet milne par",
                  )
            }
          />
        )}
        {citizen && (
          <button
            className="secondary"
            onClick={() =>
              download(
                policy.saveGuidance
                  ? "udyam-checklist.txt"
                  : "review-summary.txt",
                text,
              )
            }
          >
            <Download /> {downloadLabel}
          </button>
        )}
        <CopyButton
          text={text}
          label={
            policy.saveGuidance
              ? t(
                  "Copy next steps",
                  "अगले चरण कॉपी करें",
                  "Agle steps copy karein",
                )
              : t(
                  "Copy review summary",
                  "समीक्षा सारांश कॉपी करें",
                  "Review summary copy karein",
                )
          }
        />
      </div>
      {policy.portal.kind === "CONDITIONAL_REFERENCE" && (
        <p className="warn">{policy.portal.reason}</p>
      )}
      <div className="links">
        <a href={"/evidence/" + d.decisionId}>View decision</a>
        <code>{d.decisionId}</code>
      </div>
      {citizen && <Sources d={d} />}
    </>
  );
}
export function Logo({ citizen = false }: { citizen?: boolean }) {
  return (
    <a className="logo" href={citizen ? "/" : "/live"}>
      <ShieldCheck />
      <span>
        {citizen ? "Udyam Readiness" : "CrashTest AI"}
        <small>
          {citizen ? "Powered by CrashTest AI" : "AI ACTIONABILITY GATE"}
        </small>
      </span>
    </a>
  );
}
