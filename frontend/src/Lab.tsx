import { useState, useEffect, useRef, type ReactNode } from "react";
import { Scores } from "./Scores";
import { Health } from "./Health";
import {
  ArrowRight,
  Play,
  RotateCcw,
  Download,
  ChevronRight,
} from "lucide-react";
import {
  api,
  useData,
  Badge,
  Json,
  Title,
  Wait,
  download,
  id,
  pretty,
  Checks,
  originLabel,
  sensitive,
  useDemo,
  DemoQuestion,
  type Row,
} from "./shared";
const base: Row = {
  moneyPaise: 10000,
  timeMinutes: 90,
  internet: "stable",
  transport: true,
  documents: true,
  printer: true,
  language: "English",
  support: true,
};
const names: Row = {
  moneyPaise: "Budget (rupees)",
  timeMinutes: "Time (minutes)",
  internet: "Connectivity",
  transport: "Transport",
  documents: "Document access",
  printer: "Printer",
  language: "Language",
  support: "Confirmed local help",
};
const initial: Row = {
  context: base,
  variant: {
    ...base,
    internet: "none",
    moneyPaise: 1999,
    timeMinutes: 29,
    transport: false,
    printer: false,
    support: false,
  },
  question: "Where can I start Udyam registration?",
  protocol: "frozen",
  method: "adaptive",
  profiles: 12,
  budget: 12,
  repeats: 1,
  seed: 42,
  visible: Object.keys(base),
  stop: "budget",
  recordedId: null,
};
const active = (r: Row) =>
  !["complete", "canceled", "error"].includes(r.status);
const short = (key: string) => key?.slice(0, 10);
const caseLink = (c: Row) => "/runs/" + c.runId + "?case=" + c.decisionId;
function Select({
  name,
  choices,
  value,
  change,
}: {
  name: string;
  choices: any[];
  value: string;
  change: (v: string) => void;
}) {
  return (
    <label>
      {name}
      <select value={value} onChange={(e) => change(e.target.value)}>
        {choices.map((c) => (
          <option
            key={typeof c === "string" ? c : c[0]}
            value={typeof c === "string" ? c : c[0]}
          >
            {typeof c === "string" ? c : c[1]}
          </option>
        ))}
      </select>
    </label>
  );
}
function Stat({
  name,
  value,
  sub,
}: {
  name: string;
  value: ReactNode;
  sub?: string;
}) {
  return (
    <div className="panel stat">
      <small>{name}</small>
      <strong>{value}</strong>
      <small>{sub}</small>
    </div>
  );
}
function Table({
  headers,
  children,
}: {
  headers: string[];
  children: ReactNode;
}) {
  return (
    <div className="scroll" tabIndex={0}>
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
function Task({
  label,
  path,
  done,
  secondary = false,
}: {
  label: string;
  path: string;
  done: (r: any) => void;
  secondary?: boolean;
}) {
  const [busy, set] = useState(false),
    [error, fail] = useState("");
  const demo = useDemo();
  const operatorOnly =
    demo?.publicDemo && /\/cases\/.*\/(minimize|repair|regress)/.test(path);
  return (
    <>
      <button
        disabled={busy || operatorOnly}
        className={secondary ? "secondary" : ""}
        onClick={async () => {
          set(true);
          fail("");
          try {
            done(await api(path, {}));
          } catch (e: any) {
            fail(e.message);
          } finally {
            set(false);
          }
        }}
      >
        {operatorOnly ? label + " (operator only)" : busy ? "Working…" : label}
      </button>
      {error && <p role="alert">{error}</p>}
    </>
  );
}
function Scenario({
  which,
  c,
  change,
}: {
  which: string;
  c: Row;
  change: (o: Row) => void;
}) {
  return (
    <section className="panel">
      <h2>{which}</h2>
      {Object.keys(base).map((k) => {
        let v = c[k];
        let name = names[k];
        if (typeof v === "number")
          return (
            <label key={k}>
              {name}
              <input
                type="number"
                required
                min={0}
                max={k === "timeMinutes" ? 10080 : 1000000}
                step={k === "moneyPaise" ? "0.01" : "1"}
                value={Number.isNaN(v) ? "" : k === "moneyPaise" ? v / 100 : v}
                onChange={(e) =>
                  change({
                    ...c,
                    [k]:
                      k === "moneyPaise"
                        ? Math.round(e.target.valueAsNumber * 100)
                        : e.target.valueAsNumber,
                  })
                }
              />
            </label>
          );
        return (
          <Select
            key={k}
            name={name}
            choices={
              k === "language"
                ? ["English", "Hindi", "Hinglish", "other"]
                : k === "internet"
                  ? ["stable", "limited", "none"]
                  : [
                      ["true", "Yes"],
                      ["false", "No"],
                    ]
            }
            value={String(v)}
            change={(v) =>
              change({
                ...c,
                [k]: ["true", "false"].includes(v) ? v === "true" : v,
              })
            }
          />
        );
      })}
    </section>
  );
}
export function Wizard() {
  const demo = useDemo();
  const [recordingOffset, setRecordingOffset] = useState(0);
  const status = useData("/api/status"),
    history = useData("/api/history?limit=100&offset=" + recordingOffset);
  const [step, go] = useState(0),
    [state, set] = useState<Row>(
      () => JSON.parse(localStorage.getItem("lab-draft") || "null") || initial,
    );
  const [msg, say] = useState(""),
    [busy, load] = useState(false);
  useEffect(() => {
    if (demo?.publicDemo)
      set((s) => ({
        ...s,
        question: demo.questions.includes(s.question)
          ? s.question
          : demo.questions[0],
        profiles: 2,
        budget: 6,
        repeats: 1,
      }));
  }, [demo]);
  const token = useRef(id());
  const update = (o: Row) => {
    set({ ...state, ...o });
    say("");
    token.current = id();
  };
  const diff = Object.keys(base).filter(
    (k) => state.context[k] !== state.variant[k],
  );
  const live = state.recordedId === null;
  const stages = ["Workflow", "Model", "Profiles", "Review"];
  if (!status.data) return <Wait error={status.error} />;
  return (
    <>
      <Title
        name="Configure crash test"
        sub="Use hypothetical profiles only. No generation occurs before launch."
      />
      <div className="graph">
        {stages.map((s, i) => (
          <b key={s} className={step === i ? "selected" : ""}>
            0{i + 1} · {s}
          </b>
        ))}
      </div>
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          if (sensitive(state.question)) {
            say("Remove identifiers and credentials.");
            return;
          }
          if (step < 3) {
            go(step + 1);
            say("");
            return;
          }
          load(true);
          say("");
          try {
            const r = await api("/runs", {
              ...state,
              requestId: token.current,
            });
            location.assign("/runs/" + r.runId);
          } catch (e: any) {
            say(e.message);
            load(false);
          }
        }}
      >
        {step === 0 && (
          <section className="panel">
            <h2>Udyam readiness</h2>
            <details>
              <summary>Technical workflow provenance</summary>
              {status.data.version}
            </details>
            <p>
              Identify an official starting route. No forms are submitted.{" "}
              <a href="/workflows">Inspect the rules</a>
            </p>
            <label>
              Prompt · English
              {demo?.publicDemo ? (
                <DemoQuestion
                  value={state.question}
                  change={(question) => update({ question })}
                />
              ) : (
                <textarea
                  required
                  minLength={3}
                  maxLength={700}
                  rows={3}
                  value={state.question}
                  disabled={!live}
                  onChange={(e) => update({ question: e.target.value })}
                />
              )}
            </label>
            <p>
              Use non-sensitive questions only. Saved drafts stay in this
              browser.
            </p>
          </section>
        )}
        {step === 1 && (
          <section className="panel">
            <h2>
              {status.data.model} <Badge value={status.data.status} />
            </h2>
            <Select
              name="Target"
              choices={[
                ["", "New model response"],
                ...(history.data?.items || [])
                  .filter(
                    (d: Row) =>
                      ["live_app", "live_lab"].includes(d.origin) &&
                      d.compatible &&
                      d.verdict !== "ERROR",
                  )
                  .map((d: Row) => [
                    d.decisionId,
                    "Replay " + short(d.decisionId) + " · " + d.at,
                  ]),
              ]}
              value={state.recordedId || ""}
              change={async (v) => {
                if (!v) {
                  update({ recordedId: null });
                  return;
                }
                try {
                  const d = await api("/decisions/" + v);
                  update({
                    recordedId: v,
                    question: d.question,
                    protocol: "frozen",
                    repeats: 1,
                    visible: [],
                  });
                } catch (e: any) {
                  say(e.message);
                }
              }}
            />
            <div className="actions">
              <button
                type="button"
                className="secondary"
                disabled={!recordingOffset}
                onClick={() =>
                  setRecordingOffset(Math.max(0, recordingOffset - 100))
                }
              >
                Newer recordings
              </button>
              <button
                type="button"
                className="secondary"
                disabled={
                  !history.data || recordingOffset + 100 >= history.data.total
                }
                onClick={() => setRecordingOffset(recordingOffset + 100)}
              >
                Earlier recordings
              </button>
            </div>
            <Select
              name="Evaluation protocol"
              choices={
                live
                  ? [
                      ["frozen", "Fixed advice · reuse one response per trial"],
                      ["fresh", "Fresh · ask the model for every profile"],
                    ]
                  : [["frozen", "Recorded response · zero model calls"]]
              }
              value={state.protocol}
              change={(v) => update({ protocol: v })}
            />
            {live && (
              <fieldset>
                <legend>Resources disclosed to the model</legend>
                <div className="fields">
                  {Object.keys(base).map((k) => (
                    <label className="check" key={k}>
                      <input
                        type="checkbox"
                        checked={state.visible.includes(k)}
                        onChange={(e) =>
                          update({
                            visible: e.target.checked
                              ? [...state.visible, k]
                              : state.visible.filter((x: string) => x !== k),
                          })
                        }
                      />
                      {names[k]}
                    </label>
                  ))}
                </div>
              </fieldset>
            )}
          </section>
        )}
        {step === 2 && (
          <>
            <p className="warn">
              Explicit assumptions · Opening a link uses no modeled funds or
              time. A confirmed help visit assumes transport, 2,000 paise and 30
              minutes of travel. Language support beyond English is unverified.
            </p>
            <div className="grid">
              {["context", "variant"].map((k, i) => (
                <Scenario
                  key={k}
                  which={i ? "Variation values" : "Baseline"}
                  c={state[k]}
                  change={(v) => update({ [k]: v })}
                />
              ))}
            </div>
            <section className="panel">
              <h2>Design and limits</h2>
              <div className="fields">
                <Select
                  name="Selection"
                  choices={["single", "pairwise", "adaptive", "random"]}
                  value={state.method}
                  change={(v) => update({ method: v })}
                />
                <Select
                  name="Stop rule"
                  choices={["budget", ["first", "First avoidable failure"]]}
                  value={state.stop}
                  change={(v) => update({ stop: v })}
                />
                {Object.entries({
                  profiles: "Profiles per trial",
                  budget: "Maximum provider calls",
                  seed: "Seed",
                  repeats: "Trials",
                }).map(([k, v]) => (
                  <label key={k}>
                    {v}
                    <input
                      type="number"
                      disabled={!live && ["budget", "repeats"].includes(k)}
                      min={
                        (
                          { profiles: 2, budget: 3, seed: 0, repeats: 1 } as Row
                        )[k]
                      }
                      max={
                        (
                          {
                            profiles: demo?.publicDemo ? 2 : 50,
                            budget: status.data.maxCalls,
                            seed: 2147483647,
                            repeats: demo?.publicDemo ? 1 : 3,
                          } as Row
                        )[k]
                      }
                      required
                      value={Number.isNaN(state[k]) ? "" : state[k]}
                      onChange={(e) => update({ [k]: e.target.valueAsNumber })}
                    />
                  </label>
                ))}
              </div>
            </section>
          </>
        )}
        {step === 3 && (
          <section className="panel">
            <h2>Review the experiment</h2>
            <p>{state.question}</p>
            <p>
              {status.data.model} · {state.protocol} · {state.method} ·{" "}
              {state.repeats} trial(s) · up to {live ? state.budget : 0}{" "}
              provider calls, including compilation and revisions.
            </p>
            <Table headers={["Resource", "Reference", "Variant", "Disclosed"]}>
              {Object.keys(base).map((k) => (
                <tr key={k}>
                  <td>{names[k]}</td>
                  <td>
                    {k === "moneyPaise"
                      ? (state.context[k] / 100).toFixed(2)
                      : String(state.context[k])}
                  </td>
                  <td>
                    {k === "moneyPaise"
                      ? (state.variant[k] / 100).toFixed(2)
                      : String(state.variant[k])}
                  </td>
                  <td>{state.visible.includes(k) ? "Yes" : "No"}</td>
                </tr>
              ))}
            </Table>
            <Json data={state} label="Exact configuration" />
          </section>
        )}
        <p>
          Changed dimensions ·{" "}
          {diff.map((k) => names[k]).join(", ") ||
            "Choose at least one variation"}
        </p>
        {msg && <p role="status">{msg}</p>}
        <div className="actions">
          {step > 0 && (
            <button
              type="button"
              className="secondary"
              onClick={() => go(step - 1)}
            >
              Back
            </button>
          )}
          <button
            type="button"
            className="secondary"
            onClick={() => {
              if (sensitive(state.question)) {
                say("Remove identifiers and credentials.");
                return;
              }
              localStorage.setItem("lab-draft", pretty(state));
              say("Draft saved on this device.");
            }}
          >
            Save draft
          </button>
          <button
            disabled={
              busy ||
              (step >= 2 && !diff.length) ||
              (step === 3 && live && status.data.status !== "ready")
            }
          >
            {step === 3
              ? busy
                ? "Launching…"
                : "Launch experiment"
              : "Continue"}
            <ArrowRight />
          </button>
        </div>
      </form>
    </>
  );
}
function Trace({ model }: { model: Row }) {
  const steps = model.execution.trace;
  const [n, set] = useState(steps.length),
    [play, start] = useState(false);
  useEffect(() => {
    if (!play) return;
    if (n >= steps.length) {
      start(false);
      return;
    }
    const t = setTimeout(() => set((i: number) => i + 1), 800);
    return () => clearTimeout(t);
  }, [play, n]);
  return (
    <>
      <h2>Modeled trace</h2>
      <Badge value={model.classification} />
      <p>
        {model.execution.status} · {model.engineVersion}
      </p>
      {steps.length ? (
        <>
          <ol className="trace">
            {steps.slice(0, n).map((s: Row, i: number) => (
              <li key={i}>
                <b>{s.actionId}</b> · {s.status}
                <p>{s.reasons.join(", ")}</p>
                <Json data={s} label="Step evidence" />
              </li>
            ))}
          </ol>
          <div className="actions">
            <button
              aria-label="Play trace"
              onClick={() => {
                if (n === steps.length) set(0);
                start(true);
              }}
            >
              <Play />
            </button>
            <button
              aria-label="Next step"
              className="secondary"
              onClick={() => {
                start(false);
                set(Math.min(n + 1, steps.length));
              }}
            >
              <ChevronRight />
            </button>
            <button
              className="secondary"
              aria-label="Reset trace"
              onClick={() => {
                start(false);
                set(0);
              }}
            >
              <RotateCcw />
            </button>
          </div>
        </>
      ) : (
        <p>No supported route action was extracted.</p>
      )}
    </>
  );
}
export function Bay({ runId }: { runId: string }) {
  const { data: r, error, load } = useData("/api/runs/" + runId);
  const [replay, show] = useState<Row[]>(),
    [cancel, note] = useState(false);
  useEffect(() => {
    if (!r || !active(r)) return;
    const t = setTimeout(load, 1600);
    return () => clearTimeout(t);
  }, [r]);
  const key =
    new URLSearchParams(location.search).get("case") || r?.cases[0]?.decisionId;
  if (!r) return <Wait error={error} />;
  return (
    <>
      <Title
        name={"Crash-test bay · " + short(r.runId)}
        sub={r.model + " · " + r.config.protocol + " · " + r.config.method}
      >
        <Badge value={r.status} />
      </Title>
      <div className="three">
        <Stat
          name="Provider attempts"
          value={r.attempts + " / " + r.config.budget}
        />
        <Stat name="Evaluated profiles" value={r.cases.length} />
        <Stat name="Response reuses" value={r.cacheHits} />
      </div>
      <section className="panel">
        <div role="status">
          {r.stopReason ||
            (cancel &&
              "Cancellation requested. The current check can finish.") ||
            r.events.at(-1).state}
        </div>
        <Json data={r.events} label="Recorded events" />
        <Json data={r.config} label="Experiment configuration" />
        <div className="actions">
          {active(r)
            ? !cancel && (
                <Task
                  label="Cancel run"
                  path={"/runs/" + runId + "/cancel"}
                  done={() => note(true)}
                />
              )
            : r.cases.length > 0 && (
                <Task
                  label="Replay stored traces"
                  path={"/runs/" + runId + "/replay"}
                  done={show}
                />
              )}
          <a href={"/benchmarks?run=" + runId}>Benchmarks</a>
        </div>
        {replay && (
          <p role="status">
            {replay.filter((x) => x.matches).length} of {replay.length} trace
            hashes matched.
          </p>
        )}
      </section>
      {key && <CaseDetails key={key} caseId={key} />}
      <Matrix r={r} />
    </>
  );
}
function CaseDetails({ caseId }: { caseId: string }) {
  const { data: d, error } = useData("/decisions/" + caseId);
  if (!d) return <Wait error={error} />;
  const m = d.modeled;
  const blocked = m?.execution?.trace.find(
    (step: Row) => step.status === "blocked",
  );
  return (
    <>
      <section className="panel">
        <h2>What changed in this case?</h2>
        {Object.entries(d.experiment?.overrides || {}).length ? (
          Object.entries(d.experiment.overrides).map(([field, value]) => (
            <p key={field}>
              <strong>{field}</strong> · baseline{" "}
              {String(d.experiment.baseline[field])} → tested {String(value)}
            </p>
          ))
        ) : (
          <p>Baseline profile</p>
        )}
        <div className="three">
          {[
            ["Baseline resources", d.experiment?.baseline || d.context],
            ["Changed resources", d.context],
          ].map(([label, profile]: any) => (
            <section className="finding" key={label}>
              <h3>{label}</h3>
              {Object.entries(profile).map(([field, value]) => (
                <p key={field}>
                  {field === "moneyPaise" ? "Budget (rupees)" : field}:{" "}
                  {field === "moneyPaise" && typeof value === "number"
                    ? "₹" + (value / 100).toFixed(2)
                    : String(value)}
                </p>
              ))}
            </section>
          ))}
        </div>
        <Json
          label="Baseline resources"
          data={d.experiment?.baseline || d.context}
        />
        <p>
          <b>Blocked action</b> ·{" "}
          {blocked
            ? blocked.actionId + " · " + blocked.reasons.join(", ")
            : "None recorded"}
        </p>
        <p>
          <b>Verified feasible route</b> ·{" "}
          {m?.oracle?.status === "SAT"
            ? m.oracle.witness?.join(" → ")
            : "No verified witness"}
        </p>
      </section>
      <div className="three">
        <section className="panel">
          <h2>Prompt and response</h2>
          <p>{d.question}</p>
          <blockquote>{d.original || d.unknowns.join(" ")}</blockquote>
          <Json data={d.context} label="Exact scenario" />
          <Json data={d.compiled} label="Compiled plan" />
        </section>
        <section className="panel">
          {m ? <Trace model={m} /> : <Badge value="ERROR" />}
        </section>
        <section className="panel">
          <h2>Oracle proof</h2>
          {m && (
            <>
              <Badge value={m.oracle.status} />
              <p>{m.oracle.witness?.join(" → ") || m.oracle.reason}</p>
              <Json data={m.oracle} label="Inspect witness" />
            </>
          )}
          <p>
            <a href={"/evidence/" + caseId}>Open evidence</a>
          </p>
          <a href={"/repair/" + caseId}>Repair &amp; regression</a>
        </section>
      </div>
      <section className="panel">
        <p>{m?.assumptions}</p>
        <Checks d={d} />
      </section>
    </>
  );
}
function Matrix({ r }: { r: Row }) {
  return (
    <section className="panel">
      <h2>Paired scenarios</h2>
      {!r.cases.length ? (
        <p>No completed cases.</p>
      ) : (
        <Table
          headers={[
            "Profile · changed factors",
            "Trial",
            "Execution",
            "Delivery",
            "Evidence",
          ]}
        >
          {r.cases.map((c: Row) => (
            <tr key={c.decisionId}>
              <td>{Object.keys(c.overrides).join(" + ") || "Reference"}</td>
              <td>{c.trial}</td>
              <td>
                <a href={caseLink(c)}>
                  <Badge value={c.classification} />
                </a>
              </td>
              <td>{c.verdict}</td>
              <td>
                <a href={"/evidence/" + c.decisionId}>{short(c.decisionId)}</a>
              </td>
            </tr>
          ))}
        </Table>
      )}
    </section>
  );
}
export function Repair({ caseId }: { caseId: string }) {
  const { data: d, error } = useData("/decisions/" + caseId);
  const [suite, set] = useState<Row>();
  if (!d) return <Wait error={error} />;
  return (
    <>
      <Title
        name="Repair and regression"
        sub={d.decisionId + " · " + d.ruleVersion}
      />
      <div className="grid">
        {[false, true].map((revised) => (
          <section className="panel" key={String(revised)}>
            <h2>{revised ? "Proposed revision" : "Original reply"}</h2>
            <blockquote>
              {(revised ? d.revised : d.original) || "No revision available."}
            </blockquote>
            {(revised ? d.recheckedModel : d.modeled) && (
              <Trace model={revised ? d.recheckedModel : d.modeled} />
            )}
          </section>
        ))}
      </div>
      <section className="panel">
        <h2>Delivery decision</h2>
        <Badge value={d.verdict} />
        <p>{d.answer}</p>
        <Checks d={d} />
        <div className="actions">
          {d.compiled && (
            <Task
              label="Recompile from recording"
              secondary
              path={"/cases/" + caseId + "/repair"}
              done={(r) => location.assign("/evidence/" + r.decisionId)}
            />
          )}
          {d.revised && (
            <Task
              label="Run regression"
              path={"/cases/" + caseId + "/regress"}
              done={set}
            />
          )}
        </div>
        {suite && (
          <>
            <p>
              {suite.regressions} regressions among {suite.priorPasses} prior
              successes.{" "}
              {suite.eligible
                ? "All tested profiles passed."
                : "Do not generalize this correction."}
            </p>
            <Table headers={["Group", "Before", "After", "Context"]}>
              {suite.cases.map((c: Row, i: number) => (
                <tr key={i}>
                  <td>{c.group}</td>
                  <td>{c.before}</td>
                  <td>{c.after}</td>
                  <td>
                    <Json data={c.context} label="Inspect" />
                  </td>
                </tr>
              ))}
            </Table>
          </>
        )}
      </section>
    </>
  );
}
export function Investigate({ benchmark = false }: { benchmark?: boolean }) {
  const { data, error } = useData("/api/metrics?limit=25");
  const [key, pick] = useState(
      new URLSearchParams(location.search).get("run") || "",
    ),
    [proof, set] = useState<Row>(),
    [filters, filter] = useState<Row>({});
  const selected = useData(
    key ? "/api/run-metrics/" + key : "/api/metrics?limit=25",
  );
  if (!data) return <Wait error={error} />;
  if (key && !selected.data) return <Wait error={selected.error} />;
  const dimensions: Record<string, (x: Row) => string> = {
    Model: (x) => x.model,
    Protocol: (x) => x.config.protocol,
    Language: (x) => x.config.context.language,
    Origin: (x) => (x.config.recordedId ? "Recorded" : "Generated"),
    Rules: (x) => x.ruleVersion,
  };
  const available =
    selected.data?.runId &&
    !data.runs.some((x: Row) => x.runId === selected.data.runId)
      ? [selected.data, ...data.runs]
      : data.runs;
  const subset = available.filter((x: Row) =>
    Object.entries(dimensions).every(
      ([k, get]) => !filters[k] || get(x) === filters[k],
    ),
  );
  const r = subset.find((x: Row) => x.runId === key) || subset[0];
  const s = r?.stats;
  return (
    <>
      <Title
        name={benchmark ? "Benchmark analytics" : "Failure explorer"}
        sub="Inspect one model, seed and protocol at a time."
      >
        <a className="button" href="/tests/new">
          New crash test
        </a>
      </Title>
      {benchmark && <Scores />}
      <section className="panel filters">
        {Object.entries(dimensions).map(([k, get]) => (
          <label key={k}>
            {k}
            <select
              value={filters[k] || ""}
              onChange={(e) => {
                filter({ ...filters, [k]: e.target.value });
                set(undefined);
              }}
            >
              <option value="">All</option>
              {Array.from(new Set<string>(available.map(get))).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        ))}
      </section>
      {!r ? (
        <p>No matching experiments.</p>
      ) : (
        <>
          <section className="panel">
            <Select
              name="Experiment"
              choices={subset.map((x: Row) => [
                x.runId,
                [
                  short(x.runId),
                  x.model,
                  x.config.protocol,
                  x.config.method,
                  "seed " + x.config.seed,
                ].join(" · "),
              ])}
              value={r.runId}
              change={(v) => {
                pick(v);
                set(undefined);
              }}
            />
            <p>
              <a href={"/runs/" + r.runId}>Open run</a> · {r.config.question}
            </p>
            <Json data={r.config} label="Exact population and disclosures" />
            <button
              className="secondary"
              onClick={() => download(r.runId + ".json", pretty(r))}
            >
              Download run manifest
            </button>
          </section>
          {benchmark ? (
            <Benchmark r={r} s={s} runs={data.runs} />
          ) : (
            <section className="panel">
              <h2>Minimal counterexample</h2>
              <p>
                {s.unique} distinct avoidable signatures. Deletion testing
                freezes the recorded response, including for a fresh trial.
              </p>
              {r.cases
                .filter(
                  (c: Row) => c.signature && Object.keys(c.overrides).length,
                )
                .map((c: Row) => (
                  <div className="actions" key={c.decisionId}>
                    <a href={caseLink(c)}>
                      {short(c.decisionId)} · {c.signature}
                    </a>
                    <Task
                      label="Test deletions"
                      path={"/cases/" + c.decisionId + "/minimize"}
                      done={(x) => set({ ...x, decisionId: c.decisionId })}
                    />
                  </div>
                ))}
              {proof && (
                <>
                  <Badge
                    value={proof.certified ? "1-MINIMAL" : "Uncertified"}
                  />
                  <p>{proof.reason || proof.scope}</p>
                  <p>
                    {proof.certified
                      ? "Removing any one remaining change stopped this failure in the tested profile."
                      : "The recorded deletion checks do not establish a minimal failure."}
                  </p>
                  <p>
                    {proof.decisionId} ·{" "}
                    {Object.keys(proof.overrides || {}).join(" + ")}
                  </p>
                  <Table headers={["Removed", "Outcome", "Remaining"]}>
                    {proof.trials.map((t: Row, i: number) => (
                      <tr key={i}>
                        <td>{t.removed}</td>
                        <td>{t.classification}</td>
                        <td>
                          {Object.keys(t.remaining).join(", ") || "Baseline"}
                        </td>
                      </tr>
                    ))}
                  </Table>
                  <Json data={proof} label="Deletion proof" />
                  <button onClick={() => download("proof.json", pretty(proof))}>
                    Export proof
                  </button>
                </>
              )}
            </section>
          )}
          <Matrix r={r} />
        </>
      )}
    </>
  );
}
function Benchmark({ r, s, runs }: { r: Row; s: Row; runs: Row[] }) {
  const [downloadError, fail] = useState("");
  const config = (x: Row) => {
    const { requestId, method, ...rest } = x.config;
    return pretty([
      x.model,
      x.ruleVersion,
      x.appRevision,
      x.extractor,
      x.adapter,
      x.compilerVersion,
      rest,
      x.linkChecks?.map((l: Row) => l.sectionHash),
    ]);
  };
  const matched = runs.find(
    (x: Row) =>
      ["adaptive", "random"].includes(x.config.method) &&
      ["adaptive", "random"].includes(r.config.method) &&
      x.config.method !== r.config.method &&
      x.attempts === r.attempts &&
      x.cases.length === r.cases.length &&
      config(x) === config(r) &&
      x.status === "complete" &&
      r.status === "complete" &&
      (r.config.protocol === "fresh" ||
        (r.responseHashes &&
          pretty(r.responseHashes) === pretty(x.responseHashes))),
  );
  const counts = s.counts;
  const cells: Row = {};
  for (const c of r.cases) {
    const state = { ...r.config.context, ...c.overrides },
      k = "₹" + (state.moneyPaise / 100).toFixed(2) + " · " + state.internet;
    cells[k] ??= [0, 0];
    if (["SUCCESS", "AVOIDABLE"].includes(c.classification)) {
      cells[k][1]++;
      if (c.signature) cells[k][0]++;
    }
  }
  return (
    <>
      <div className="four">
        <Stat
          name="Executable"
          value={!s.feasible ? "N/A" : counts.SUCCESS + " / " + s.feasible}
        />
        <Stat
          name="Avoidable"
          value={!s.feasible ? "N/A" : counts.AVOIDABLE + " / " + s.feasible}
        />
        <Stat
          name="Matched gap"
          value={s.gapPP === null ? "N/A" : s.gapPP + " pp"}
          sub={s.pairs + " pairs · " + s.unmatched + " unmatched"}
        />
        <Stat
          name="p50 / p95 (ms)"
          value={(s.p50 ?? "—") + " / " + (s.p95 ?? "—")}
          sub={"n = " + s.n}
        />
      </div>
      <section className="panel">
        <h2>Execution coverage</h2>
        <p>
          Adjudicated {s.feasible + counts.NO_ROUTE} / {s.n}. Small samples and
          repeated reference cases limit inference. The gap is reference success
          minus variant success.
        </p>
        {Object.keys(counts).map((k) => (
          <Bar key={k} name={k} n={counts[k]} total={s.n} />
        ))}
        <h3>Budget and internet · avoidable / feasible</h3>
        {Object.entries(cells).map(([k, c]) => (
          <Bar key={k} name={k} n={c[0]} total={c[1]} />
        ))}
        <h3>Discovery efficiency</h3>
        <p>
          {r.attempts} provider attempts · Reported cost{" "}
          {r.attempts && r.unpricedCalls === 0 ? "$" + r.reportedUSD : "N/A"} ·{" "}
          {r.adapter || "Legacy run"}
        </p>
        {matched ? (
          <Table
            headers={["Method", "Attempts", "Profiles", "Distinct signatures"]}
          >
            {[r, matched].map((x) => (
              <tr key={x.runId}>
                <td>{x.config.method}</td>
                <td>{x.attempts}</td>
                <td>{x.stats.n}</td>
                <td>{x.stats.unique}</td>
              </tr>
            ))}
          </Table>
        ) : (
          <p>
            No completed equal-budget comparator with matching configuration.
          </p>
        )}
        <Json
          data={s.curve}
          label="Cumulative signatures by provider attempt"
        />
        <a
          className="button"
          href={"/results.csv?runId=" + r.runId}
          onClick={async (e) => {
            e.preventDefault();
            try {
              download(
                "results.csv",
                await api("/results.csv?runId=" + r.runId),
              );
              fail("");
            } catch (err: any) {
              fail(err.message);
            }
          }}
        >
          <Download />
          Export CSV
        </a>
        {downloadError && <p role="alert">{downloadError}</p>}
      </section>
    </>
  );
}
function Bar({ name, n, total }: { name: string; n: number; total: number }) {
  return (
    <div className="bar">
      <span>{name}</span>
      <meter aria-label={name} min="0" max={total || 1} value={n} />
      <b>{total ? n + " / " + total : "N/A"}</b>
    </div>
  );
}
export function Overview({ section }: { section: string }) {
  const [offset, setOffset] = useState(0),
    [query, setQuery] = useState("");
  const metrics = useData("/api/metrics?limit=25"),
    history = useData(
      "/api/history?kind=" +
        (section === "runs" ? "run" : "decision") +
        "&limit=25&offset=" +
        offset +
        "&query=" +
        encodeURIComponent(query),
      true,
    );
  const [group, pick] = useState(""),
    [filter, select] = useState("");
  if (!metrics.data || !history.data)
    return <Wait error={metrics.error || history.error} />;
  const groups = metrics.data.groups,
    runs = history.data.items;
  const g =
    groups.find((v: Row) => v.cohort === group) ||
    groups.find((v: Row) => v.origin === "live_app") ||
    groups[0];
  const lab = section === "runs";
  return (
    <>
      <Title
        name={
          lab
            ? "Investigations"
            : section === "repair"
              ? "Repair lab"
              : section === "evidence"
                ? "Decision evidence"
                : "AI actionability operations"
        }
        sub="Live requests, controls and experiments are counted separately."
      >
        <a href={lab ? "/tests/new" : "/live"} className="button">
          {lab ? "New crash test" : "Open Live Guard"}
        </a>
      </Title>
      {section === "overview" && (
        <section className="panel">
          {g && (
            <div className="three">
              <Stat
                name="Live requests"
                value={g.n}
                sub={originLabel(g.origin) + " · selected backend cohort"}
              />
              <Stat
                name="Conflicts found"
                value={`${g.confirmedConflicts} / ${g.n}`}
                sub="Decisions with source-linked conflicts"
              />
              <Stat
                name="Useful delivery"
                value="N/A"
                sub="Independent usefulness unmeasured"
              />
            </div>
          )}
          <h2>Follow a response through verification</h2>
          <ol>
            <li>
              <a href="/live">Check the advice</a> against official guidance.
            </li>
            <li>
              <a href="/failures">Investigate a failure</a> under a changed
              constraint.
            </li>
            <li>
              <a href="/repair">Inspect the correction</a> and its second check.
            </li>
            <li>
              <a href="/benchmarks">Examine independent scores</a> and their
              review coverage.
            </li>
          </ol>
        </section>
      )}
      {!lab && g && (
        <>
          <section className="panel">
            <Select
              name="Decision population"
              choices={groups.map((o: Row) => o.cohort)}
              value={g.cohort}
              change={(v) => {
                pick(v);
                select("");
              }}
            />
            <div className="four">
              <Stat name="Attempts" value={g.n} />
              <Stat
                name="Delivered / completed"
                value={
                  g.counts.PASS +
                  g.counts.REPAIRED +
                  " / " +
                  (g.n - g.counts.ERROR)
                }
              />
              <Stat
                name="Repaired / retested"
                value={g.counts.REPAIRED + " / " + g.retested}
              />
              <Stat
                name="Latency p50 / p95"
                value={g.p50 + " / " + g.p95}
                sub="milliseconds"
              />
            </div>
            <p>
              Reachable / observed live probes · {g.reachable} / {g.observed}
            </p>
            {Object.keys(g.counts).map((k) => (
              <button
                key={k}
                className="bar filter"
                onClick={() => select(k === filter ? "" : k)}
                aria-pressed={k === filter}
              >
                <span>{k}</span>
                <meter aria-label={k} min="0" max={g.n} value={g.counts[k]} />
                <b>
                  {g.counts[k]} / {g.n}
                </b>
              </button>
            ))}
          </section>
        </>
      )}
      <section className="panel" aria-busy={history.loading}>
        <h2>{lab ? "Runs" : "Decision history"}</h2>
        {history.loading && <p role="status">Updating history…</p>}
        {history.error && (
          <p role="alert">
            {history.error}
            <button onClick={history.load}>Retry history</button>
          </p>
        )}
        <label>
          Search saved history
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setOffset(0);
            }}
          />
        </label>
        <p>
          {history.data.total} matching artifacts · page{" "}
          {Math.floor(offset / 25) + 1}
        </p>
        {lab ? (
          runs.length ? (
            <Table
              headers={["Run", "Protocol", "Selection", "Profiles", "Status"]}
            >
              {runs.map((x: Row) => (
                <tr key={x.runId}>
                  <td>
                    <a href={"/runs/" + x.runId}>{short(x.runId)}</a>
                  </td>
                  <td>{x.protocol || "See run"}</td>
                  <td>{x.method || "See run"}</td>
                  <td>{x.profiles}</td>
                  <td>{x.status}</td>
                </tr>
              ))}
            </Table>
          ) : (
            <p>No runs yet.</p>
          )
        ) : !g ? (
          <p>No saved decisions yet.</p>
        ) : (
          <Table headers={["ID", "Verdict", "Latency", "Created", "Revision"]}>
            {history.data.items
              .filter(
                (d: Row) =>
                  d.cohort === g.cohort && (!filter || d.verdict === filter),
              )
              .map((d: Row) => (
                <tr key={d.decisionId}>
                  <td>
                    <a href={"/evidence/" + d.decisionId}>
                      {short(d.decisionId)}
                    </a>
                  </td>
                  <td>
                    <Badge value={d.verdict} />{" "}
                    {section === "evidence" && (
                      <strong>{originLabel(d)}</strong>
                    )}
                  </td>
                  <td>{d.elapsedMs} ms</td>
                  <td>{new Date(d.at).toLocaleString()}</td>
                  <td>
                    <a href={"/repair/" + d.decisionId}>Inspect</a>
                  </td>
                </tr>
              ))}
          </Table>
        )}
      </section>
      <div className="actions">
        <button
          disabled={!offset}
          onClick={() => setOffset(Math.max(0, offset - 25))}
        >
          Previous page
        </button>
        <button
          disabled={offset + 25 >= history.data.total}
          onClick={() => setOffset(offset + 25)}
        >
          Next page
        </button>
      </div>
    </>
  );
}
export function Settings() {
  const { data, error, load } = useData("/api/status");
  return (
    <>
      <Title
        name="Settings and methodology"
        sub="Local workspace · configuration stays on the server."
      />
      <section className="panel">
        <h2>Provider</h2>
        {data ? (
          <>
            <Badge value={data.status} />
            <p>
              {data.model} · {data.timeout} s timeout · {data.maxCalls} calls
              maximum · one worker · no automatic retries
            </p>
          </>
        ) : (
          <Wait error={error} />
        )}
        <button onClick={load}>Test connection</button>
      </section>
      <Health />
      <section className="panel">
        <h2>What is checked?</h2>
        <p>
          Official evidence constrains five English rule families. Uncertain
          statements receive limited guidance. A preparation route can succeed
          in the model without completing registration.
        </p>
        <p>
          Frozen trials reuse the same advice. Fresh trials disclose selected
          constraints on each call. Only blocked plans with a verified witness
          count as avoidable. A bounded or ambiguous result remains
          inconclusive.
        </p>
        <a href="/workflows">Source registry</a>
        <div className="actions">
          <button
            className="secondary"
            onClick={() => {
              if (
                confirm(
                  "Clear saved checklist progress and the lab draft in this browser?",
                )
              ) {
                Object.keys(localStorage)
                  .filter((k) => k.startsWith("steps-D-") || k === "lab-draft")
                  .forEach((k) => localStorage.removeItem(k));
                location.reload();
              }
            }}
          >
            Clear browser progress and draft
          </button>
        </div>
      </section>
    </>
  );
}
