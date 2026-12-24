import { words } from "./inclusion";
import { useState, useEffect, type ReactNode } from "react";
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
export async function api(path: string, body?: unknown): Promise<any> {
  if (
    body &&
    typeof body === "object" &&
    ["advice", "question"].some((k) =>
      sensitive(String((body as Row)[k] || "")),
    )
  )
    throw Error("Remove identifiers, contact details and credentials.");
  const options: RequestInit = {
    headers: {
      "Content-Type": "application/json",
      ...(key ? { "X-Gate-Key": key } : {}),
    },
  };
  if (body !== undefined) {
    options.method = "POST";
    options.body = JSON.stringify(body);
  }
  let res = await fetch(path, options);
  if (res.status === 401 && !key) {
    key =
      prompt(
        "Enter the server gate key for this page. Never enter a model key.",
      ) || "";
    if (key) return api(path, body);
  }
  if (res.ok && res.headers.get("content-type")?.includes("text/csv"))
    return res.text();
  const data = await res.json();
  if (!res.ok && !data.decisionId)
    throw Error(data.detail || "Network request failed");
  return data;
}
let key = "";
export function useData(path: string) {
  const [data, set] = useState<any>();
  const [error, fail] = useState("");
  function load() {
    fail("");
    api(path)
      .then(set)
      .catch((e) => fail(e.message));
  }
  useEffect(load, [path]);
  return { data, set, load, error };
}
export function Wait({ error }: { error?: string }) {
  return (
    <p role="status" className={error ? "warn" : "muted"}>
      {error || "Loading…"}
    </p>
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
  return (
    <details>
      <summary>{label}</summary>
      <pre>{pretty(data)}</pre>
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
          <small>
            {JSON.stringify(f.expected)} · {f.start}–{f.end}
          </small>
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
  const text = [
    d.answer,
    ...(d.translationStatus && d.canonicalAnswer ? [d.canonicalAnswer] : []),
    ...d.unknowns,
    ...d.checklist.map(
      (s: string, i: number) => (done.includes(i) ? "[x] " : "[ ] ") + s,
    ),
    portal,
    d.decisionId,
    "Independent preparation guidance only.",
  ].join("\n");
  return (
    <>
      <div className="between">
        <Badge value={d.verdict} />
        <small>{d.elapsedMs} ms</small>
      </div>
      <p className="answer">{d.answer}</p>
      {d.translationStatus && d.canonicalAnswer && (
        <details>
          <summary>{t("Checked guidance in English", "अंग्रेज़ी में जाँचा गया उत्तर", "English mein checked guidance")}</summary>
          <p lang="en">{d.canonicalAnswer}</p>
        </details>
      )}
      {d.unknowns.map((s: string) => (
        <p className="warn" key={s}>
          {s}
        </p>
      ))}
      {citizen && d.checklist.length > 0 && (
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
              {done.length} / {d.checklist.length} {t("checked", "पूरे", "poore")}
            </small>
          </div>
          {d.checklist.map((s: string, i: number) => (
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
            {t("Progress stays in this browser. Checking a step does not submit anything.", "प्रगति इसी ब्राउज़र में रहती है। सही का निशान लगाने से आवेदन जमा नहीं होता।", "Progress isi browser mein rehti hai. Tick karne se application submit nahi hoti.")}
          </small>
        </>
      )}
      <div className="actions">
        <Portal
          label={t(
            "Open official portal",
            "आधिकारिक पोर्टल खोलें",
            "Official portal kholein",
          )}
        />
        {citizen && d.checklist.length > 0 && (
          <button
            className="secondary"
            onClick={() => download("udyam-checklist.txt", text)}
          >
            <Download />{" "}
            {t(
              "Download checklist",
              "सूची डाउनलोड करें",
              "Checklist download karein",
            )}
          </button>
        )}
        <CopyButton text={citizen ? text : d.answer} label={t("Copy next steps", "अगले चरण कॉपी करें", "Agle steps copy karein")} />
      </div>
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
