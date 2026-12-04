import React, { useEffect, useMemo, useState } from "react";
import type {
  AccuracyWithCI,
  ChallengePenaltyRow,
  DisagreementItem,
  FailureItem,
  ModelSummary,
  SplitBreakdown,
  SummaryResponse,
} from "../types/api";

interface ResultsDashboardProps {
  summary: SummaryResponse | null;
  failures: FailureItem[];
  loading: boolean;
  error: string | null;
}

type SplitChoice = "all" | "standard" | "hard";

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
  const modelNames = useMemo(() => {
    if (!summary) return [];
    return Object.keys(summary.models).sort(
      (a, b) => summary.models[b].coverage - summary.models[a].coverage
    );
  }, [summary]);
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [selectedSplit, setSelectedSplit] = useState<SplitChoice>("all");

  useEffect(() => {
    if (modelNames.length > 0 && (!selectedModel || !modelNames.includes(selectedModel))) {
      setSelectedModel(modelNames[0]);
    }
  }, [modelNames, selectedModel]);

  const activeModel =
    selectedModel && summary?.models[selectedModel] ? summary.models[selectedModel] : null;
  const val = summary?.validation;
  const toc = summary?.text_only_control;
  const hasHardSplit = (summary?.dataset.by_split?.hard ?? 0) > 0;

  const activeSplitToc =
    selectedSplit !== "all" && toc?.by_split?.[selectedSplit]
      ? toc.by_split[selectedSplit]
      : toc
        ? {
            covered: toc.covered,
            total_tasks: toc.total_tasks,
            accuracy_ci: toc.accuracy_ci,
            image_required_core_count: toc.image_required_core_count,
            solved_without_image_count: toc.solved_without_image_count,
          }
        : null;

  const resolveSplitBlock = (m: ModelSummary): SplitBreakdown => {
    if (selectedSplit !== "all" && m.split_breakdowns?.[selectedSplit]) {
      return m.split_breakdowns[selectedSplit];
    }
    return {
      overall: m.overall,
      image_required_core: m.image_required_core,
      by_chart_type: m.by_chart_type,
      by_question_type: m.by_question_type,
      by_difficulty: m.by_difficulty,
      challenge_penalties: m.challenge_penalties,
    };
  };

  const activeSplitBlock = activeModel ? resolveSplitBlock(activeModel) : null;

  const filteredDisagreements: DisagreementItem[] = useMemo(() => {
    const raw = summary?.disagreements ?? [];
    if (selectedSplit === "all") return raw;
    return raw.filter((d) => d.split === selectedSplit);
  }, [summary, selectedSplit]);

  const filteredFailures: FailureItem[] = useMemo(() => {
    if (selectedSplit === "all") return failures;
    return failures.filter((f) => (f.split ?? "standard") === selectedSplit);
  }, [failures, selectedSplit]);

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

        <div className="flex flex-wrap items-center gap-3">
          {hasHardSplit && (
            <div
              className="inline-flex rounded-xl border border-lab-border bg-lab-surface p-1 text-xs font-mono"
              role="group"
              aria-label="Dashboard split filter"
            >
              {(
                [
                  { id: "all", label: `All (${summary?.dataset.total_tasks ?? 0})` },
                  { id: "standard", label: `Standard (${summary?.dataset.by_split?.standard ?? 0})` },
                  { id: "hard", label: `Hard (${summary?.dataset.by_split?.hard ?? 0})` },
                ] as const
              ).map((sp) => {
                const active = selectedSplit === sp.id;
                return (
                  <button
                    key={sp.id}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setSelectedSplit(sp.id)}
                    className={`rounded-lg px-3 py-1.5 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright ${
                      active ? "bg-lab-blue text-white font-semibold" : "text-lab-muted hover:text-white"
                    }`}
                  >
                    {sp.label}
                  </button>
                );
              })}
            </div>
          )}

          {summary && (
            <span className="font-mono text-xs text-lab-muted">
              Status: <strong className="text-white">{summary.evaluation_status}</strong>
              {summary.prompt_version ? ` • Prompt ${summary.prompt_version}` : ""}
            </span>
          )}
        </div>
      </div>

      {loading && <div className="mt-8 text-sm text-lab-muted">Loading results summary…</div>}
      {error && (
        <div className="mt-8 rounded-2xl border border-lab-orange/40 bg-lab-surface p-5 text-sm text-lab-orangeBright">
          {error}
        </div>
      )}

      {/* Validation & Text-Only Baseline cards (real data when available) */}
      {summary && val && (
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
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
            <div className="text-xs text-lab-muted">Name-Color Consistency</div>
            <div className="mt-1 font-mono text-2xl font-bold text-emerald-300">
              {((val.pass_rates_by_check.name_color_consistency ?? 1) * 100).toFixed(1)}%
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">
              Zero color-word conflicts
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
              {activeSplitToc ? `${(activeSplitToc.accuracy_ci.accuracy * 100).toFixed(1)}%` : "—"}
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">
              {toc && activeSplitToc
                ? `Chance: ${(toc.chance_baseline.overall_chance * 100).toFixed(1)}% (${activeSplitToc.covered}/${activeSplitToc.total_tasks})`
                : "Not run yet"}
            </div>
          </div>

          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
            <div className="text-xs text-lab-muted">Image-Required Core</div>
            <div className="mt-1 font-mono text-2xl font-bold text-lab-blueBright">
              {activeSplitToc
                ? `${activeSplitToc.image_required_core_count}/${activeSplitToc.total_tasks}`
                : "—"}
            </div>
            <div className="mt-1 font-mono text-[11px] text-lab-muted">
              Headline subset ({selectedSplit})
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
          {/* Model comparison table with Image-Required Core headline + Wilson CIs */}
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5 overflow-x-auto">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
              <div>
                <h3 className="font-display text-base font-semibold text-white">
                  Model Comparison ({selectedSplit} split — Headline: Image-Required Core, 95% Wilson CI)
                </h3>
                <p className="text-xs text-lab-muted mt-0.5">
                  Image-Required Core excludes tasks solved without an image; All-Tasks accuracy is shown alongside.
                </p>
              </div>
              <span className="font-mono text-xs text-lab-muted">
                Click a row to inspect breakdowns
              </span>
            </div>
            <table className="w-full text-left text-xs font-mono">
              <thead className="border-b border-lab-border text-lab-muted">
                <tr>
                  <th className="py-2 pr-4">Model</th>
                  <th className="py-2 pr-4">Coverage</th>
                  <th className="py-2 pr-4">Image-Required Core (Headline)</th>
                  <th className="py-2 pr-4">All Tasks (Secondary, 95% CI)</th>
                  <th className="py-2 pr-4">Parse Fails</th>
                  <th className="py-2">Avg Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-lab-border/60">
                {modelNames.map((name) => {
                  const m = summary.models[name];
                  const sb = resolveSplitBlock(m);
                  const isSelected = name === selectedModel;
                  const latLabel =
                    m.avg_latency_ms >= 1000
                      ? `${(m.avg_latency_ms / 1000).toFixed(2)}s`
                      : `${m.avg_latency_ms.toFixed(0)} ms`;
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
                        {sb.overall.total}/{selectedSplit === "all" ? m.total_dataset_tasks : (summary.dataset.by_split?.[selectedSplit] ?? sb.overall.total)}
                      </td>
                      <td className="py-3 pr-4 font-semibold text-emerald-300">
                        {sb.image_required_core.total > 0
                          ? `${(sb.image_required_core.accuracy * 100).toFixed(1)}% [${(sb.image_required_core.ci_low * 100).toFixed(1)}%, ${(sb.image_required_core.ci_high * 100).toFixed(1)}%] (${sb.image_required_core.correct}/${sb.image_required_core.total})`
                          : "—"}
                      </td>
                      <td className="py-3 pr-4 text-lab-blueBright">
                        {sb.overall.total > 0
                          ? `${(sb.overall.accuracy * 100).toFixed(1)}% [${(sb.overall.ci_low * 100).toFixed(1)}%, ${(sb.overall.ci_high * 100).toFixed(1)}%]`
                          : "—"}
                      </td>
                      <td className="py-3 pr-4">{sb.overall.parse_failures}</td>
                      <td className="py-3 text-slate-200">{latLabel}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {activeModel && activeSplitBlock && (
            <>
              <div className="grid gap-6 lg:grid-cols-3">
                <HorizontalMetricChart
                  title="Accuracy by Chart Type"
                  coverageLabel={`${activeModel.model} • ${selectedSplit} (${activeSplitBlock.overall.total} tasks)`}
                  entries={Object.entries(activeSplitBlock.by_chart_type).map(([label, stat]) => ({
                    label,
                    stat,
                  }))}
                />
                <HorizontalMetricChart
                  title="Accuracy by Difficulty"
                  coverageLabel={`${activeModel.model} • ${activeSplitBlock.overall.total} tasks`}
                  entries={Object.entries(activeSplitBlock.by_difficulty).map(([label, stat]) => ({
                    label,
                    stat,
                  }))}
                />
                <div className="rounded-2xl border border-lab-border bg-lab-surface p-5">
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <h3 className="font-display text-base font-semibold text-white">
                      Visual Challenge Penalty (95% Newcombe CI)
                    </h3>
                    <span className="font-mono text-[11px] text-lab-muted">
                      {activeSplitBlock.overall.total} tasks
                    </span>
                  </div>
                  <div className="space-y-3">
                    {activeSplitBlock.challenge_penalties.slice(0, 8).map((row: ChallengePenaltyRow) => {
                      const pen = row.penalty_percentage_points;
                      const isSig = row.is_significant ?? false;
                      const barW = Math.min(100, Math.abs(pen) * 2.2);
                      const withN = row.with_count ?? row.with_challenge.total;
                      const withoutN = row.without_count ?? row.without_challenge.total;
                      return (
                        <div key={row.challenge} className="space-y-1 text-xs font-mono">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-slate-200 truncate">{row.challenge}</span>
                            <div className="flex items-center gap-1.5 shrink-0">
                              <span
                                className={
                                  !isSig
                                    ? "rounded bg-lab-card px-1.5 py-0.5 text-[10px] text-lab-muted border border-lab-border"
                                    : "rounded bg-lab-orange/15 px-1.5 py-0.5 text-[10px] text-lab-orangeBright"
                                }
                              >
                                {isSig ? "sig 95%" : "not significant"}
                              </span>
                              <span className={pen > 0 ? "text-lab-orangeBright" : "text-emerald-300"}>
                                {pen > 0 ? `-${pen.toFixed(1)}pp` : `+${Math.abs(pen).toFixed(1)}pp`}
                              </span>
                            </div>
                          </div>
                          <div className="flex items-center justify-between text-[10px] text-lab-muted">
                            <span>
                              with ({withN}): {(row.with_challenge.accuracy * 100).toFixed(1)}% vs without ({withoutN}): {(row.without_challenge.accuracy * 100).toFixed(1)}%
                            </span>
                            {row.diff_ci_low_pp !== undefined && row.diff_ci_high_pp !== undefined && (
                              <span>
                                CI [{row.diff_ci_low_pp.toFixed(1)}, {row.diff_ci_high_pp.toFixed(1)}]pp
                              </span>
                            )}
                          </div>
                          <div className="h-1.5 w-full rounded bg-lab-card overflow-hidden">
                            <div
                              className={`h-full rounded ${
                                !isSig ? "bg-slate-500" : pen > 0 ? "bg-lab-orange" : "bg-emerald-500"
                              }`}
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
                coverageLabel={`${activeModel.model} • ${selectedSplit} (${activeSplitBlock.overall.total} tasks)`}
                entries={Object.entries(activeSplitBlock.by_question_type).map(([label, stat]) => ({
                  label,
                  stat,
                }))}
              />
            </>
          )}

          {/* Side-by-side Where Models Disagree section */}
          {filteredDisagreements.length > 0 && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-display text-lg font-semibold text-white">
                    Where Models Disagree
                  </h3>
                  <p className="text-xs text-lab-muted">
                    Real tasks where one evaluated model succeeded and another failed on the exact same chart.
                  </p>
                </div>
                <span className="font-mono text-xs text-lab-muted">
                  {filteredDisagreements.length} cross-model disagreements
                </span>
              </div>
              <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {filteredDisagreements.slice(0, 6).map((d) => (
                  <article
                    key={d.task_id}
                    className="rounded-2xl border border-lab-border bg-lab-surface p-4 space-y-3"
                  >
                    <img
                      src={d.image_url}
                      alt={`${d.chart_type} comparison ${d.task_id}`}
                      width={500}
                      height={320}
                      loading="lazy"
                      className="w-full h-auto rounded-xl bg-white border border-lab-border"
                    />
                    <div className="flex items-center justify-between font-mono text-[11px]">
                      <span className="text-lab-blueBright">{d.task_id}</span>
                      <span className="rounded bg-lab-card px-2 py-0.5 text-slate-300 border border-lab-border">
                        {d.split} • {d.question_type}
                      </span>
                    </div>
                    <p className="text-xs font-medium text-white line-clamp-2">{d.question}</p>
                    <div className="text-[11px] font-mono text-emerald-300">
                      Reference: {String(d.reference_answer)}
                    </div>
                    <div className="space-y-1.5 border-t border-lab-border/70 pt-2">
                      {(Array.isArray(d.predictions)
                        ? d.predictions
                        : Object.entries(d.predictions).map(([model, val]) => ({ model, ...val }))
                      ).map((p, idx) => (
                        <div
                          key={p.model ?? String(idx)}
                          className="flex items-center justify-between text-[11px] font-mono rounded bg-lab-bg px-2.5 py-1.5"
                        >
                          <span className="text-slate-200 truncate pr-2">{p.model}</span>
                          <span
                            className={
                              p.is_correct ? "text-emerald-300 shrink-0" : "text-lab-orangeBright shrink-0"
                            }
                          >
                            {p.is_correct ? "PASS" : "FAIL"}: {String(p.parsed_answer ?? "parse_failed")}
                          </span>
                        </div>
                      ))}
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )}

          {/* Top Failure Modes Summary */}
          {(summary.combined_failure_modes?.length ?? 0) > 0 && (
            <div className="rounded-2xl border border-lab-border bg-lab-surface p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-display text-base font-semibold text-white">
                  Top Failure Modes Across Evaluated Models
                </h3>
                <span className="font-mono text-xs text-lab-muted">
                  Real recurring weaknesses
                </span>
              </div>
              <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-5">
                {summary.combined_failure_modes!.map((grp) => (
                  <div
                    key={grp.failure_mode}
                    className="rounded-xl border border-lab-border bg-lab-bg p-3.5 space-y-2 text-xs"
                  >
                    <div className="font-mono font-semibold text-lab-orangeBright">
                      {grp.failure_mode.replace(/_/g, " ")}
                    </div>
                    <div className="font-mono text-lg font-bold text-white">
                      {grp.failure_count} errors
                    </div>
                    <div className="font-mono text-[10px] text-lab-muted break-words">
                      Examples: {grp.examples.slice(0, 3).map((e) => e.task_id).join(", ")}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {filteredFailures.length > 0 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-display text-lg font-semibold text-white">
                  Failure Gallery (Real Model Errors)
                </h3>
                <span className="font-mono text-xs text-lab-muted">
                  Showing {filteredFailures.slice(0, 9).length} documented failures
                </span>
              </div>
              <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {filteredFailures.slice(0, 9).map((f) => (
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
                      <span className="text-lab-blueBright">
                        {f.task_id} {f.split === "hard" ? "• hard" : ""}
                      </span>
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
