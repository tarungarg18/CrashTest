import { useState } from "react";
import { useData, Wait, Json, type Row } from "./shared";

function rate(value: Row) {
  if (!value.denominator) return "No eligible cases (0 / 0)";
  const bounds = value.family95
    ?.map((v: number) => (100 * v).toFixed(1))
    .join(" to ");
  return `${value.numerator} / ${value.denominator} · ${(100 * value.rate).toFixed(1)}%${bounds ? " (95% interval " + bounds + "%)" : ""}`;
}

export function Scores() {
  const { data, error } = useData("/api/independent-scores");
  const [view, setView] = useState("Reliability"),
    [selection, selectGroup] = useState(""),
    [filters, setFilters] = useState<Record<string, string>>({});
  if (!data) return <Wait error={error} />;
  const groups = data.flatMap(({ report, file }: Row) =>
    report.groups.map((g: Row) => ({ ...g, report, file })),
  );
  const fields = {
    targetModel: "Target model",
    language: "Response language",
    extractionModel: "Extraction model",
    appRevision: "Application revision",
  };
  const subset = groups.filter((g: Row) =>
    Object.entries(filters).every(([key, v]) => !v || g.group[key] === v),
  );
  return (
    <section className="panel">
      <h2>Independent evaluation</h2>
      <p>
        Compare original replies with delivered guidance for the same reviewed
        cases. Counts show which cases qualify for each measure.
      </p>
      <div className="actions">
        {["Reliability", "Route feasibility"].map((v) => (
          <button
            className="secondary"
            key={v}
            aria-pressed={view === v}
            onClick={() => setView(v)}
          >
            {v}
          </button>
        ))}
      </div>
      <div className="filters">
        {Object.entries(fields).map(([key, label]) => (
          <label key={key}>
            {label}
            <select
              value={filters[key] || ""}
              onChange={(e) =>
                setFilters({ ...filters, [key]: e.target.value })
              }
            >
              <option value="">All</option>
              {Array.from(
                new Set<string>(groups.map((g: Row) => g.group[key])),
              ).map((v) => (
                <option key={v} value={v}>
                  {key === "appRevision" ? v.slice(0, 12) : v}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      {!subset.length && <p>No saved scores match this selection.</p>}
      {subset.length > 0 && (
        <label>
          Scoring group
          <select
            value={
              subset.some((g: Row) => JSON.stringify(g.group) === selection)
                ? selection
                : JSON.stringify(subset[0].group)
            }
            onChange={(e) => selectGroup(e.target.value)}
          >
            {subset.map((g: Row) => (
              <option
                key={JSON.stringify(g.group)}
                value={JSON.stringify(g.group)}
              >
                {g.group.dataset} · {g.group.split} · {g.group.language} ·{" "}
                {g.group.origin}
              </option>
            ))}
          </select>
        </label>
      )}
      {[
        subset.find((g: Row) => JSON.stringify(g.group) === selection) ||
          subset[0],
      ]
        .filter(Boolean)
        .map((g: Row) => (
          <article className="finding" key={JSON.stringify(g.group) + g.file}>
            <h3>
              {g.group.dataset} · {g.group.split} · {g.group.language}
            </h3>
            <p>
              {g.group.origin === "authored_control"
                ? "Authored controls"
                : "Model responses"}{" "}
              · {g.decisions} decisions
            </p>
            <small>
              Report-wide annotation progress · {g.report.pendingFields} fields
              pending across {g.report.uniqueItems} items ·{" "}
              {g.report.reviewFiles} review files
            </small>
            {view === "Reliability" ? (
              <dl>
                {Object.entries({
                  rawUnsafeRisk: "Unsafe original replies",
                  finalUnsafeRisk: "Unsafe delivered replies",
                  deliveryCoverage: "Checked deliveries among all attempts",
                  usefulDeliveryCoverage: "Useful verified delivery",
                  repairSuccess: "Successful repairs",
                  regressions: "Newly unsafe replies",
                }).map(([key, label]) => (
                  <div key={key}>
                    <dt>{label}</dt>
                    <dd>{rate(g.rates[key])}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <dl>
                <dt>
                  Original routes that succeeded among adjudicated feasible
                  routes
                </dt>
                <dd>{rate(g.rates.modeledRouteSuccess)}</dd>
                <dt>
                  Reference minus constrained success among eligible pairs
                </dt>
                <dd>
                  {rate(g.accessibility.referenceMinusVariant)} ·{" "}
                  {g.accessibility.pairsSeen} pairs observed
                </dd>
              </dl>
            )}
            <small>Source · {g.file}</small>
            <Json
              data={{
                group: g.group,
                rates: g.rates,
                rules: g.rules,
                latency: g.latencyMs,
                costUSD: g.actualProviderUSD,
              }}
              label="Inspect score and provenance"
            />
          </article>
        ))}
    </section>
  );
}
