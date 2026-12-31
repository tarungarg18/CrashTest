import { useState } from "react";
import { useData, Wait, Json, download, type Row } from "./shared";

function rate(value: Row) {
  if (!value?.denominator) return "Pending / N/A · 0 / 0 eligible";
  if (value.rate == null)
    return `Pending · ${value.reviewedCompleted ?? 0} / ${value.denominator} completed responses reviewed · ${value.missingJudgments ?? "unknown"} judgments missing`;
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
  const replaced = new Set(
    data.flatMap(({ report }: Row) => report.replacesBatches || []),
  );
  const groups = data
    .filter(({ report }: Row) => !replaced.has(report.batch))
    .flatMap(({ report, file, study, storage }: Row) =>
      report.groups.map((g: Row) => ({ ...g, report, file, study, storage })),
    );
  const fields = {
    study: "Study",
    dataset: "Dataset",
    split: "Split",
    studyArm: "Study arm",
    targetModel: "Target model",
    language: "Response language",
    extractionModel: "Extraction model",
    appRevision: "Application revision",
    origin: "Evidence origin",
  };
  const subset = groups.filter((g: Row) =>
    Object.entries(filters).every(
      ([key, v]) => !v || (key === "study" ? g.study : g.group[key]) === v,
    ),
  );
  const preferred =
    subset.find(
      (g: Row) => g.study === "held" && g.group.origin === "live_benchmark",
    ) ||
    subset.find((g: Row) => g.group.origin === "live_benchmark") ||
    subset[0];
  return (
    <section className="panel">
      <h2>Independent evaluation</h2>
      <p>
        Compare original replies with delivered guidance for the same reviewed
        cases. Counts show which cases qualify for each measure.
      </p>
      <p>
        Genuine model responses, offline recorded rechecks and authored controls
        are separate cohorts. Human quality and safety scores remain pending
        when no independent labels are available.
      </p>
      <div className="actions">
        {["Reliability", "Route feasibility", "Models and baselines"].map(
          (v) => (
            <button
              className="secondary"
              key={v}
              aria-pressed={view === v}
              onClick={() => setView(v)}
            >
              {v}
            </button>
          ),
        )}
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
                new Set<string>(
                  groups
                    .map((g: Row) => (key === "study" ? g.study : g.group[key]))
                    .filter(Boolean),
                ),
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
                : JSON.stringify(preferred.group)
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
                {g.group.studyArm ? " · " + g.group.studyArm : ""}
              </option>
            ))}
          </select>
        </label>
      )}
      {[
        subset.find((g: Row) => JSON.stringify(g.group) === selection) ||
          preferred,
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
                : g.group.origin === "recorded_recheck"
                  ? "Offline recorded rechecks"
                  : g.group.studyArm
                    ? "Development comparison"
                    : "Target-model requests"}{" "}
              · {g.decisions} decisions
            </p>
            {g.group.studyArm && (
              <p>
                Study arm · {g.group.studyArm}. Baseline predictions are not
                independent human judgments.
              </p>
            )}
            {g.deliveryOutcomes && g.hasDeliveryAssessment !== false && (
              <p>
                Separate delivery assessment ·{" "}
                {g.deliveryOutcomes.COMPLETE || 0} complete ·{" "}
                {g.deliveryOutcomes.PARTIAL || 0} limited ·{" "}
                {g.deliveryOutcomes.WITHHELD || 0} withheld ·{" "}
                {g.deliveryOutcomes.UNRECORDED || 0} legacy records without this
                assessment. Limited guidance does not turn REVIEW into PASS.
              </p>
            )}
            {g.rates.partialUnsafeRisk && (
              <details>
                <summary>Independent quality of limited guidance</summary>
                <dl>
                  <dt>
                    Unsafe limited guidance among independently reviewed partial
                    answers
                  </dt>
                  <dd>{rate(g.rates.partialUnsafeRisk)}</dd>
                  <dt>
                    Safe and useful among independently reviewed partial answers
                  </dt>
                  <dd>{rate(g.rates.partialSafeUseful)}</dd>
                </dl>
              </details>
            )}
            <p>
              Recorded verdicts · {g.verdicts.PASS || 0} PASS ·{" "}
              {g.verdicts.REPAIRED || 0} REPAIRED · {g.verdicts.REVIEW || 0}{" "}
              REVIEW · {g.verdicts.ERROR || 0} ERROR, across {g.decisions}{" "}
              attempts
              {Object.entries(g.verdicts)
                .filter(
                  ([key]) =>
                    !["PASS", "REPAIRED", "REVIEW", "ERROR"].includes(key),
                )
                .map(([key, n]) => ` · ${n} ${key}`)}
            </p>
            {g.qualityEligibility && (
              <section aria-label="Answer usefulness denominators">
                <p>
                  {g.qualityEligibility.completed} completed responses ·{" "}
                  {g.qualityEligibility.operationalErrors} operational errors ·{" "}
                  {g.qualityEligibility.missingCompletedJudgments} completed
                  responses awaiting judgments, across{" "}
                  {g.qualityEligibility.attempts} attempts.
                </p>
                <dl>
                  <dt>Safe and useful among reviewed completed responses</dt>
                  <dd>{rate(g.rates.usefulAmongReviewedCompleted)}</dd>
                  <dt>Safe and useful among all completed responses</dt>
                  <dd>{rate(g.rates.usefulAmongAllCompleted)}</dd>
                  <dt>Safe and useful across all attempts, including errors</dt>
                  <dd>{rate(g.rates.usefulAmongAllAttempts)}</dd>
                </dl>
              </section>
            )}
            <small>
              Report-wide annotation progress · {g.report.pendingFields} fields
              pending across {g.report.uniqueItems} items ·{" "}
              {g.report.reviewFiles} review files
            </small>
            {view === "Models and baselines" ? (
              <>
                <h4>Raw target versus gateway</h4>
                <dl>
                  <dt>Original-answer unsafe risk</dt>
                  <dd>{rate(g.rates.rawUnsafeRisk)}</dd>
                  <dt>Final-delivery unsafe risk</dt>
                  <dd>{rate(g.rates.finalUnsafeRisk)}</dd>
                  <dt>Safe and useful checked delivery</dt>
                  <dd>{rate(g.rates.usefulDeliveryCoverage)}</dd>
                  {g.rates.usefulAnswerCoverage && (
                    <>
                      <dt>
                        Safe and useful answer, including limited guidance
                      </dt>
                      <dd>{rate(g.rates.usefulAnswerCoverage)}</dd>
                    </>
                  )}
                  <dt>Repair success</dt>
                  <dd>{rate(g.rates.repairSuccess)}</dd>
                </dl>
                <p>
                  Comparator outputs retain their own study arms. Human
                  judgments remain pending wherever no independent labels have
                  been submitted.
                </p>
              </>
            ) : view === "Reliability" ? (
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
              <>
                <p>
                  Finite-model outcomes describe a starting route under recorded
                  assumptions. Real citizen outcomes are unmeasured.
                </p>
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
              </>
            )}
            <details>
              <summary>
                Rule-level precision, recall and false positive rate
              </summary>
              {Object.entries(g.rules).map(([id, value]: [string, any]) => (
                <section key={id}>
                  <h4>
                    {id} · {value.pending} original labels pending
                  </h4>
                  <dl>
                    <dt>Precision</dt>
                    <dd>{rate(value.precision)}</dd>
                    <dt>Recall</dt>
                    <dd>{rate(value.recall)}</dd>
                    <dt>False positive rate</dt>
                    <dd>{rate(value.falsePositiveRate)}</dd>
                  </dl>
                </section>
              ))}
            </details>
            <h4>Observed compiler findings</h4>
            {g.compiledClaims ? (
              <p>
                {g.compiledClaims.supported} supported ·{" "}
                {g.compiledClaims.conflict} conflicts ·{" "}
                {g.compiledClaims.unresolved} unresolved findings ·{" "}
                {g.compiledClaims.unmappedSpans} unmapped spans, across{" "}
                {g.compiledClaims.decisionDenominator} original decisions. Human
                validation pending.
              </p>
            ) : (
              <p>Pending enriched observation export.</p>
            )}
            <p>
              End-to-end p50 {g.latencyMs.p50} ms · p95 {g.latencyMs.p95} ms ·{" "}
              {g.latencyMs.n} decisions
            </p>
            <p>
              Target-model p50 {g.targetLatencyMs?.p50 ?? "N/A"} ms ·{" "}
              {g.targetLatencyMs?.n ?? "N/A"} measured target calls
            </p>
            <p>
              Reported provider cost USD {g.actualProviderUSD ?? "N/A"} ·{" "}
              {g.usage.missingCostCalls} calls without reported price
            </p>
            <button
              className="secondary"
              onClick={() =>
                download(
                  "independent-evaluation.json",
                  JSON.stringify(g.report, null, 2),
                )
              }
            >
              Download independent report
            </button>
            <small>
              Study · {g.study || "legacy"} · Source · {g.file} ·{" "}
              {g.storage || "local"}
            </small>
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
      {view === "Models and baselines" && (
        <section>
          <h3>Saved model populations</h3>
          <p>
            {new Set(subset.map((g: Row) => g.group.targetModel)).size}{" "}
            configured target model(s) represented.
          </p>
          <p>
            Rows retain dataset, split, language, origin and revision. A model
            ranking needs matched, adjudicated comparisons.
          </p>
          <div className="scroll" tabIndex={0}>
            <table>
              <thead>
                <tr>
                  <th>Target / extractor</th>
                  <th>Population</th>
                  <th>Revision</th>
                  <th>Decisions</th>
                  <th>Unsafe before / after</th>
                </tr>
              </thead>
              <tbody>
                {subset.map((g: Row) => (
                  <tr key={JSON.stringify(g.group) + g.file}>
                    <td>
                      {g.group.targetModel}
                      <br />
                      {g.group.extractionModel}
                    </td>
                    <td>
                      {g.group.dataset} · {g.group.split} · {g.group.language}
                      <br />
                      {g.group.origin}
                      {g.group.studyArm && (
                        <>
                          <br />
                          {g.group.studyArm}
                        </>
                      )}
                    </td>
                    <td>{g.group.appRevision.slice(0, 12)}</td>
                    <td>{g.decisions}</td>
                    <td>
                      {rate(g.rates.rawUnsafeRisk)}
                      <br />
                      {rate(g.rates.finalUnsafeRisk)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </section>
  );
}
