import React, { useEffect, useMemo, useState } from "react";
import type { AccuracyWithCI, FailureItem, SummaryResponse } from "../types/api";

interface ResultsDashboardProps {
  summary: SummaryResponse | null;
  failures: FailureItem[];
  loading: boolean;
  error: string | null;
}

const HorizontalMetricChart: React.FC<{
  title: string;
  coverageLabel: string;
  entries: Array<{ label: string; stat: AccuracyWithCI }>;
}> = ({ title, coverageLabel, entries }) => {
  return (
    <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
      <div className="flex items-center justify-between gap-2 mb-4">
        <h3 className="font-display text-base font-semibold text-white">{title}</h3>
        <span className="font-mono text-[11px] text-lab-muted">{coverageLabel}</span>
      </div>
      {entries.length === 0 ? (
        <p className="text-xs text-lab-muted">No entries for this breakdown.</p>
      ) : (
        <div className="space-y-2.5">
          {entries.map(({ label, stat }) => {
            const pct = Math.round(stat.accuracy * 1000) / 10;
            const loPct = Math.round(stat.ci_low * 1000) / 10;
            const hiPct = Math.round(stat.ci_high * 1000) / 10;
            return (
              <div key={label} className="space-y-1">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-slate-200 truncate pr-2">{label}</span>
                  <span className="text-lab-blueBright shrink-0">
                    {pct.toFixed(1)}% ({stat.correct}/{stat.total})
                  </span>
                </div>
                <svg
                  viewBox="0 0 300 14"
                  className="w-full h-3.5 overflow-visible"
                  role="img"
                  aria-label={`${label}: ${pct.toFixed(1)}% (95% CI ${loPct}% to ${hiPct}%)`}
                >
                  <rect x={0} y={3} width={300} height={8} rx={4} fill="#111A30" />
                  <rect
                    x={0}
                    y={3}
                    width={Math.max(2, stat.accuracy * 300)}
                    height={8}
                    rx={4}
                    fill="#3B82F6"
                  />
                  {/* Wilson 95% CI whisker */}
                  <line
                    x1={stat.ci_low * 300}
                    y1={7}
                    x2={stat.ci_high * 300}
                    y2={7}
                    stroke="#F97316"
                    strokeWidth={2}
                  />
                  <line
                    x1={stat.ci_low * 300}
                    y1={2}
                    x2={stat.ci_low * 300}
                    y2={12}
                    stroke="#F97316"
                    strokeWidth={1.5}
                  />
                  <line
                    x1={stat.ci_high * 300}
                    y1={2}
                    x2={stat.ci_high * 300}
                    y2={12}
                    stroke="#F97316"
                    strokeWidth={1.5}
                  />
                </svg>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export const ResultsDashboard: React.FC<ResultsDashboardProps> = ({
  summary,
  failures,
  loading,
  error,
}) => {
  const modelNames = useMemo(() => (summary ? Object.keys(summary.models) : []), [summary]);
  const [selectedModel, setSelectedModel] = useState<string>("");

  useEffect(() => {
    if (modelNames.length > 0 && (!selectedModel || !modelNames.includes(selectedModel))) {
      setSelectedModel(modelNames[0]);
    }
  }, [modelNames, selectedModel]);

  const activeModel = selectedModel && summary?.models[selectedModel] ? summary.models[selectedModel] : null;
  const val = summary?.validation;
  const toc = summary?.text_only_control;

  return (
    <section id="results" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-lab-blueBright">
            Empirical Benchmark
          </p>
          <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
            Evaluation &amp; Validation Dashboard
          </h2>
        </div>
        {summary && (
          <span className="font-mono text-xs text-lab-muted">
            Status: <strong className="text-white">{summary.evaluation_status}</strong>
            {summary.prompt_version ? ` • Prompt ${summary.prompt_version}` : ""}
          </span>
        )}
      </div>

      {loading && <div className="mt-8 text-sm text-lab-muted">Loading results summary…</div>}
      {error && (
        <div className="mt-8 rounded-2xl border border-lab-orange/40 bg-lab-surface p-5 text-sm text-lab-orangeBright">
          {error}
        </div>
      )}

      {/* Validation & Text-Only Baseline cards (real data when available) */}
      {summary && val && (
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
            <div className="text-xs text-lab-muted">Render Fidelity Pass Rate</div>
            <div className="mt-1 font-mono text-2xl font-bold text-emerald-300">
              {((val.pass_rates_by_check.render_fidelity ?? 0) * 100).toFixed(1)}%
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">
              {val.pixel_verified_count}/{val.total_accepted} pixel-verified
            </div>
          </div>
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
            <div className="text-xs text-lab-muted">Mean / Max Pixel Error</div>
            <div className="mt-1 font-mono text-2xl font-bold text-white">
              {(val.mean_pixel_error_ratio * 100).toFixed(2)}%{" "}
              <span className="text-sm text-lab-muted">
                / {(val.max_pixel_error_ratio * 100).toFixed(2)}%
              </span>
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">Threshold: 1.50% span</div>
          </div>
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
            <div className="text-xs text-lab-muted">Text-Only Control vs Chance</div>
            <div className="mt-1 font-mono text-2xl font-bold text-lab-orangeBright">
              {toc ? `${(toc.accuracy_ci.accuracy * 100).toFixed(1)}%` : "—"}
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">
              {toc
                ? `Chance: ${(toc.chance_baseline.overall_chance * 100).toFixed(1)}% (${toc.covered}/${toc.total_tasks})`
                : "Not run yet"}
            </div>
          </div>
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
            <div className="text-xs text-lab-muted">Image-Required Core</div>
            <div className="mt-1 font-mono text-2xl font-bold text-lab-blueBright">
              {toc ? `${toc.image_required_core_count}/${toc.total_tasks}` : "—"}
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">
              Tasks unsolved without image
            </div>
          </div>
        </div>
      )}

      {summary && modelNames.length === 0 && (
        <div className="mt-8 rounded-2xl border border-lab-border bg-lab-surface p-8 text-center">
          <h3 className="font-display text-lg font-semibold text-white">
            No live model results recorded yet
          </h3>
          <p className="mt-2 text-sm text-lab-muted max-w-xl mx-auto">
            Run <code className="font-mono text-lab-blueBright">python -m pixelproof evaluate</code>{" "}
            and <code className="font-mono text-lab-blueBright">python -m pixelproof report</code>{" "}
            to populate <code className="font-mono">data/results/summary.json</code>. PixelProof
            never renders hardcoded or synthetic accuracies.
          </p>
        </div>
      )}

      {summary && modelNames.length > 0 && (
        <div className="mt-8 space-y-8">
          {/* Model comparison table with Wilson CIs */}
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5 overflow-x-auto">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <h3 className="font-display text-base font-semibold text-white">
                Model Comparison (Wilson 95% Confidence Intervals)
              </h3>
              <span className="font-mono text-xs text-lab-muted">
                Click a model row to inspect detailed breakdowns
              </span>
            </div>
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-lab-border text-lab-muted">
                <tr>
                  <th className="py-2 pr-4">Model</th>
                  <th className="py-2 pr-4">Coverage</th>
                  <th className="py-2 pr-4">All Tasks (95% CI)</th>
                  <th className="py-2 pr-4">Image-Required Core</th>
                  <th className="py-2 pr-4">Parse Fails</th>
                  <th className="py-2">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-lab-border/60">
                {modelNames.map((name) => {
                  const m = summary.models[name];
                  const isSelected = name === selectedModel;
                  return (
                    <tr
                      key={name}
                      onClick={() => setSelectedModel(name)}
                      className={`cursor-pointer transition-colors ${
                        isSelected ? "bg-lab-blue/15 text-white" : "hover:bg-white/5 text-slate-200"
                      }`}
                    >
                      <td className="py-3 pr-4 font-semibold">
                        {m.model}{" "}
                        <span className="ml-1 rounded bg-lab-card px-1.5 py-0.5 text-[10px] text-lab-muted">
                          {m.role} • {m.status}
                        </span>
                      </td>
                      <td className="py-3 pr-4">
                        {m.coverage}/{m.total_dataset_tasks}
                      </td>
                      <td className="py-3 pr-4 text-lab-blueBright">
                        {(m.overall.accuracy * 100).toFixed(1)}% [
                        {(m.overall.ci_low * 100).toFixed(1)}%,{" "}
                        {(m.overall.ci_high * 100).toFixed(1)}%]
                      </td>
                      <td className="py-3 pr-4 text-emerald-300">
                        {(m.image_required_core.accuracy * 100).toFixed(1)}% (
                        {m.image_required_core.correct}/{m.image_required_core.total})
                      </td>
                      <td className="py-3 pr-4">{m.overall.parse_failures}</td>
                      <td className="py-3">{m.avg_latency_ms.toFixed(0)} ms</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {activeModel && (
            <>
              <div className="grid gap-6 lg:grid-cols-3">
                <HorizontalMetricChart
                  title="Accuracy by Chart Type"
                  coverageLabel={`${activeModel.model} • ${activeModel.coverage}/${activeModel.total_dataset_tasks} tasks`}
                  entries={Object.entries(activeModel.by_chart_type).map(([label, stat]) => ({
                    label,
                    stat,
                  }))}
                />
                <HorizontalMetricChart
                  title="Accuracy by Difficulty"
                  coverageLabel={`${activeModel.model} • ${activeModel.coverage} tasks`}
                  entries={Object.entries(activeModel.by_difficulty).map(([label, stat]) => ({
                    label,
                    stat,
                  }))}
                />
                <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
                  <div className="flex items-center justify-between gap-2 mb-4">
                    <h3 className="font-display text-base font-semibold text-white">
                      Visual Challenge Penalty (pp)
                    </h3>
                    <span className="font-mono text-[11px] text-lab-muted">
                      {activeModel.coverage} tasks
                    </span>
                  </div>
                  <div className="space-y-2">
                    {activeModel.challenge_penalties.slice(0, 8).map((row) => {
                      const pen = row.penalty_percentage_points;
                      const barW = Math.min(100, Math.abs(pen) * 2.2);
                      return (
                        <div key={row.challenge} className="space-y-1 text-xs font-mono">
                          <div className="flex items-center justify-between">
                            <span className="text-slate-200 truncate pr-2">{row.challenge}</span>
                            <span className={pen > 0 ? "text-lab-orangeBright" : "text-emerald-300"}>
                              {pen > 0 ? `-${pen.toFixed(1)}pp` : `+${Math.abs(pen).toFixed(1)}pp`}
                            </span>
                          </div>
                          <div className="h-2 w-full rounded bg-lab-card overflow-hidden">
                            <div
                              className={`h-full rounded ${pen > 0 ? "bg-lab-orange" : "bg-emerald-500"}`}
                              style={{ width: `${Math.max(4, barW)}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>

              <HorizontalMetricChart
                title="Accuracy by Question Type"
                coverageLabel={`${activeModel.model} • ${activeModel.coverage}/${activeModel.total_dataset_tasks} tasks`}
                entries={Object.entries(activeModel.by_question_type).map(([label, stat]) => ({
                  label,
                  stat,
                }))}
              />
            </>
          )}

          {failures.length > 0 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-display text-lg font-semibold text-white">
                  Failure Gallery (Real Model Errors)
                </h3>
                <span className="font-mono text-xs text-lab-muted">
                  Showing {failures.slice(0, 6).length} documented failures
                </span>
              </div>
              <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {failures.slice(0, 6).map((f) => (
                  <article
                    key={`${f.model}-${f.task_id}`}
                    className="rounded-2xl border border-lab-border bg-lab-surface p-4 space-y-3"
                  >
                    <img
                      src={f.image_url}
                      alt={`${f.chart_type} failure case ${f.task_id}`}
                      width={500}
                      height={320}
                      loading="lazy"
                      className="w-full h-auto rounded-xl bg-white border border-lab-border"
                    />
                    <div className="flex items-center justify-between font-mono text-[11px]">
                      <span className="text-lab-blueBright">{f.task_id}</span>
                      <span className="text-lab-muted">{f.model}</span>
                    </div>
                    <p className="text-xs font-medium text-white line-clamp-2">{f.question}</p>
                    <div className="rounded-lg bg-lab-bg p-2.5 font-mono text-[11px] space-y-1 border border-lab-border">
                      <div className="text-lab-orangeBright">
                        Model: {String(f.model_answer ?? "parse_failed")}
                      </div>
                      <div className="text-emerald-300">
                        Reference: {String(f.reference_answer)}
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
};
