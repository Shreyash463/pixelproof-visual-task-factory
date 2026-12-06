import React, { useEffect, useMemo, useState } from "react";
import { apiClient } from "../api/client";
import type {
  AccuracyWithCI,
  ChallengePenaltyRow,
  DisagreementItem,
  FailureItem,
  GroupedFailureItem,
  MetaResponse,
  ModelSummary,
  SplitBreakdown,
  SummaryResponse,
} from "../types/api";
import { LabButton } from "./InteractiveEffects";
import { TruncatedReason } from "./TruncatedReason";

interface ResultsDashboardProps {
  meta?: MetaResponse | null;
  summary: SummaryResponse | null;
  failures: FailureItem[];
  initialGroupedFailures?: GroupedFailureItem[];
  initialGroupedTotal?: number;
  loading: boolean;
  error: string | null;
}

type SplitChoice = "all" | "standard" | "hard";

function groupFlatFailures(items: FailureItem[]): GroupedFailureItem[] {
  const map = new Map<string, GroupedFailureItem>();
  for (const f of items) {
    const existing = map.get(f.task_id);
    const verdict = {
      model: f.model,
      model_answer: f.model_answer,
      model_answer_text: f.model_answer_text ?? String(f.model_answer ?? "parse_failed"),
      is_correct: false,
      parse_failed: f.parse_failed,
    };
    if (existing) {
      if (!existing.failed_models.some((m) => m.model === f.model)) {
        existing.failed_models.push(verdict);
      }
    } else {
      map.set(f.task_id, {
        task_id: f.task_id,
        split: f.split ?? "standard",
        chart_type: f.chart_type,
        question_type: f.question_type,
        difficulty: f.difficulty,
        challenges: f.challenges,
        question: f.question,
        choices: f.choices ?? [],
        reference_answer: f.reference_answer,
        reference_answer_text: f.reference_answer_text ?? String(f.reference_answer),
        failed_models: [verdict],
        passed_models: [],
        rationale: f.rationale,
        image_url: f.image_url,
      });
    }
  }
  return Array.from(map.values());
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
  meta,
  summary,
  failures,
  initialGroupedFailures,
  initialGroupedTotal,
  loading,
  error,
}) => {
  const threshold = summary?.comparison_threshold ?? meta?.comparison_threshold ?? 30;

  const { comparedNames, probeNames } = useMemo(() => {
    if (!summary) return { comparedNames: [] as string[], probeNames: [] as string[] };
    const allKeys = Object.keys(summary.models).sort(
      (a, b) => summary.models[b].coverage - summary.models[a].coverage
    );
    const comp = allKeys.filter(
      (k) => !summary.models[k].is_probe && summary.models[k].coverage >= threshold
    );
    const prb = allKeys.filter(
      (k) => summary.models[k].is_probe || summary.models[k].coverage < threshold
    );
    return { comparedNames: comp, probeNames: prb };
  }, [summary, threshold]);

  const [selectedModel, setSelectedModel] = useState<string>("");
  const [selectedSplit, setSelectedSplit] = useState<SplitChoice>("all");

  // Interactive Failure Gallery filters + pagination state
  const [failModelFilter, setFailModelFilter] = useState<string>("");
  const [failQTypeFilter, setFailQTypeFilter] = useState<string>("");
  const [galleryItems, setGalleryItems] = useState<GroupedFailureItem[]>([]);
  const [galleryTotal, setGalleryTotal] = useState<number>(0);
  const [galleryLoading, setGalleryLoading] = useState<boolean>(false);
  const [galleryUserFiltered, setGalleryUserFiltered] = useState<boolean>(false);

  useEffect(() => {
    if (comparedNames.length > 0 && (!selectedModel || !comparedNames.includes(selectedModel))) {
      setSelectedModel(comparedNames[0]);
    } else if (comparedNames.length === 0 && probeNames.length > 0 && !selectedModel) {
      setSelectedModel(probeNames[0]);
    }
  }, [comparedNames, probeNames, selectedModel]);

  // Sync initial grouped failures when passed from App or fallback from flat failures
  useEffect(() => {
    if (galleryUserFiltered) return;
    if (initialGroupedFailures && initialGroupedFailures.length > 0) {
      setGalleryItems(initialGroupedFailures);
      setGalleryTotal(initialGroupedTotal ?? initialGroupedFailures.length);
    } else {
      const grouped = groupFlatFailures(failures);
      setGalleryItems(grouped);
      setGalleryTotal(grouped.length);
    }
  }, [initialGroupedFailures, initialGroupedTotal, failures, galleryUserFiltered]);

  const fetchFilteredFailures = async (
    splitVal: SplitChoice,
    modelVal: string,
    qTypeVal: string,
    offsetVal: number,
    append: boolean
  ) => {
    setGalleryLoading(true);
    try {
      const res = await apiClient.getFailures(
        modelVal || undefined,
        9,
        splitVal === "all" ? undefined : splitVal,
        qTypeVal || undefined,
        offsetVal
      );
      const nextItems = res.grouped_items ?? groupFlatFailures(res.items);
      const nextTotal = res.grouped_total ?? nextItems.length;
      setGalleryItems((prev) => {
        if (!append) return nextItems;
        const seen = new Set(prev.map((x) => x.task_id));
        return [...prev, ...nextItems.filter((x) => !seen.has(x.task_id))];
      });
      setGalleryTotal(nextTotal);
    } catch {
      // Preserve existing items if transient error occurs
    } finally {
      setGalleryLoading(false);
    }
  };

  const handleSplitChange = (nextSplit: SplitChoice) => {
    setSelectedSplit(nextSplit);
    setGalleryUserFiltered(true);
    void fetchFilteredFailures(nextSplit, failModelFilter, failQTypeFilter, 0, false);
  };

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
      challenge_confounded: selectedSplit === "all",
    };
  };

  const activeSplitBlock = activeModel ? resolveSplitBlock(activeModel) : null;

  const filteredDisagreements: DisagreementItem[] = useMemo(() => {
    const raw = summary?.disagreements ?? [];
    if (selectedSplit === "all") return raw;
    return raw.filter((d) => d.split === selectedSplit);
  }, [summary, selectedSplit]);

  const statusText = summary?.evaluation_status_detail || summary?.evaluation_status || "";

  return (
    <section id="results" className="mx-auto max-w-7xl px-4 py-14 sm:px-6 sm:py-16">
      <div className="space-y-2">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-lab-blueBright">
              Empirical Benchmark
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
              Evaluation &amp; Validation Dashboard
            </h2>
          </div>

          {hasHardSplit && (
            <div
              className="inline-flex self-start lg:self-auto rounded-xl border border-lab-border bg-lab-surface p-1 text-xs font-mono shrink-0"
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
                    onClick={() => handleSplitChange(sp.id)}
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
        </div>

        {summary && (
          <p className="font-mono text-xs text-lab-muted">
            <strong className="text-white">{statusText}</strong>
            {summary.prompt_version ? ` • Prompt ${summary.prompt_version}` : ""}
          </p>
        )}
      </div>

      {loading && <div className="mt-8 text-sm text-lab-muted">Loading results summary…</div>}
      {error && (
        <div className="mt-8 rounded-2xl border border-lab-orange/40 bg-lab-surface p-5 text-sm text-lab-orangeBright">
          {error}
        </div>
      )}

      {/* Validation & Text-Only Baseline cards */}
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

      {summary && comparedNames.length === 0 && probeNames.length === 0 && (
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

      {summary && (comparedNames.length > 0 || probeNames.length > 0) && (
        <div className="mt-8 space-y-8">
          {/* Model comparison table (>= threshold) + muted probe runs */}
          <div className="rounded-2xl border border-lab-border bg-lab-surface p-5 overflow-x-auto space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="font-display text-base font-semibold text-white">
                  Compared Models ({selectedSplit} split — n ≥ {threshold} tasks, Image-Required Core Headline)
                </h3>
                <p className="text-xs text-lab-muted mt-0.5">
                  Note: Models with different coverage cover different task subsets; unpaired percentages are not directly comparable (see Paired Comparison below).
                </p>
              </div>
              <span className="font-mono text-xs text-lab-muted">
                Click a row to inspect breakdowns
              </span>
            </div>

            {comparedNames.length > 0 && (
              <table className="w-full min-w-[760px] text-left text-xs font-mono">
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
                  {comparedNames.map((name) => {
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
                        <td className="py-3 pr-4 font-semibold min-w-[210px]">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="whitespace-nowrap">{m.model}</span>
                            <span className="inline-block whitespace-nowrap rounded bg-lab-card px-1.5 py-0.5 text-[10px] text-lab-muted">
                              {m.role} • {m.status}
                            </span>
                          </div>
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
            )}

            {probeNames.length > 0 && (
              <div className="rounded-xl border border-lab-border/70 bg-lab-bg/70 p-3.5 space-y-2">
                <div className="font-mono text-xs text-lab-muted">
                  Probe runs: too few tasks to compare (&lt; {threshold} tasks)
                </div>
                <div className="grid gap-2 sm:grid-cols-3 text-xs font-mono text-lab-muted">
                  {probeNames.map((name) => {
                    const pm = summary.models[name];
                    return (
                      <div
                        key={name}
                        className="flex items-center justify-between rounded-lg border border-lab-border/60 bg-lab-card/50 px-3 py-2"
                      >
                        <span className="text-slate-300">{pm.model}</span>
                        <span>n/a (n = {pm.coverage})</span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Paired Model Comparison */}
          {(summary.paired_comparisons?.length ?? 0) > 0 && (
            <div className="rounded-2xl border border-lab-border bg-lab-surface p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-display text-base font-semibold text-white">
                    Paired Comparison (Exact Same Tasks — Image-Required Core)
                  </h3>
                  <p className="text-xs text-lab-muted mt-0.5">
                    Matches both models on identical tasks evaluated by both (95% Newcombe paired CI &amp; two-sided McNemar test).
                  </p>
                </div>
                <span className="font-mono text-xs text-lab-muted">
                  Split view: {selectedSplit}
                </span>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                {summary.paired_comparisons!.map((pair) => {
                  const block =
                    selectedSplit !== "all" && pair.by_split_image_core?.[selectedSplit]
                      ? pair.by_split_image_core[selectedSplit]
                      : (pair.image_core_shared ?? pair.all_shared);
                  if (!block) return null;
                  return (
                    <div
                      key={`${pair.model_a}-${pair.model_b}`}
                      className="rounded-xl border border-lab-border bg-lab-bg p-4 space-y-3 text-xs font-mono"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-white font-semibold">
                          {pair.model_a} vs {pair.model_b}
                        </span>
                        <span className="text-lab-blueBright">{block.n_common} shared core tasks</span>
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <div className="rounded bg-lab-card p-2.5">
                          <div className="text-[11px] text-lab-muted">{pair.model_a}</div>
                          <div className="text-sm font-semibold text-emerald-300">
                            {(block.acc_a.accuracy * 100).toFixed(1)}% ({block.acc_a.correct}/{block.n_common})
                          </div>
                        </div>
                        <div className="rounded bg-lab-card p-2.5">
                          <div className="text-[11px] text-lab-muted">{pair.model_b}</div>
                          <div className="text-sm font-semibold text-lab-blueBright">
                            {(block.acc_b.accuracy * 100).toFixed(1)}% ({block.acc_b.correct}/{block.n_common})
                          </div>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                        <span className="text-white">
                          Paired Δ (A − B):{" "}
                          <strong className={block.diff_pp >= 0 ? "text-emerald-300" : "text-lab-orangeBright"}>
                            {block.diff_pp >= 0 ? `+${block.diff_pp.toFixed(1)}` : block.diff_pp.toFixed(1)}pp
                          </strong>{" "}
                          [{block.ci_low_pp.toFixed(1)}, {block.ci_high_pp.toFixed(1)}]pp
                        </span>
                        <span className="text-lab-muted">McNemar p = {block.mcnemar_p_value.toFixed(4)}</span>
                      </div>
                      <div className="grid grid-cols-4 gap-1.5 text-center text-[10px] text-lab-muted">
                        <div className="rounded bg-lab-surface py-1">Both ✓: <strong className="text-white">{block.both_right}</strong></div>
                        <div className="rounded bg-lab-surface py-1">Only A ✓: <strong className="text-emerald-300">{block.only_a_right}</strong></div>
                        <div className="rounded bg-lab-surface py-1">Only B ✓: <strong className="text-lab-orangeBright">{block.only_b_right}</strong></div>
                        <div className="rounded bg-lab-surface py-1">Both ✕: <strong className="text-white">{block.both_wrong}</strong></div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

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
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <h3 className="font-display text-base font-semibold text-white">
                      Challenge Effects (95% Newcombe CI)
                    </h3>
                    <span className="font-mono text-[11px] text-lab-muted">
                      {activeSplitBlock.overall.total} tasks
                    </span>
                  </div>
                  <p className="font-mono text-[10px] text-lab-muted mb-2.5">
                    with minus without; negative means worse with the challenge
                  </p>
                  {selectedSplit === "all" && hasHardSplit && (
                    <div className="mb-3 rounded-lg border border-lab-orange/40 bg-lab-orange/10 px-2.5 py-2 text-[11px] text-lab-orangeBright">
                      Confounded: hard-split tasks stack challenges. See the Standard view for single-challenge effects.
                    </div>
                  )}
                  <div className="space-y-3">
                    {activeSplitBlock.challenge_penalties.slice(0, 8).map((row: ChallengePenaltyRow) => {
                      const delta = row.penalty_percentage_points;
                      const isSig = row.is_significant ?? false;
                      const barW = Math.min(100, Math.abs(delta) * 2.2);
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
                              <span className={delta < 0 ? "text-lab-orangeBright" : "text-emerald-300"}>
                                {delta > 0 ? `+${delta.toFixed(1)}pp` : `${delta.toFixed(1)}pp`}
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
                          {selectedSplit === "all" && row.stratified_diff_pp !== null && row.stratified_diff_pp !== undefined && (
                            <div className="text-[10px] text-slate-400">
                              Stratified matched Δ ({row.stratified_strata_count} strata):{" "}
                              {row.stratified_diff_pp > 0 ? `+${row.stratified_diff_pp.toFixed(1)}` : row.stratified_diff_pp.toFixed(1)}pp{" "}
                              ({row.stratified_is_significant ? "sig 95%" : "not significant"})
                            </div>
                          )}
                          <div className="h-1.5 w-full rounded bg-lab-card overflow-hidden">
                            <div
                              className={`h-full rounded ${
                                !isSig ? "bg-slate-500" : delta < 0 ? "bg-lab-orange" : "bg-emerald-500"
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

          {/* Side-by-side Where Models Disagree */}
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
                    className="min-w-0 overflow-hidden rounded-2xl border border-lab-border bg-lab-surface p-4 space-y-3"
                  >
                    <img
                      src={d.image_url}
                      alt={`${d.chart_type} comparison ${d.task_id}`}
                      width={500}
                      height={320}
                      loading="lazy"
                      className="w-full h-auto rounded-xl bg-white border border-lab-border"
                    />
                    <div className="flex items-center justify-between gap-2 font-mono text-[11px]">
                      <span className="text-lab-blueBright">{d.task_id}</span>
                      <span className="rounded bg-lab-card px-2 py-0.5 text-slate-300 border border-lab-border truncate">
                        {d.split} • {d.question_type}
                      </span>
                    </div>
                    <p className="text-xs font-medium text-white line-clamp-2 break-words">{d.question}</p>
                    <div className="text-[11px] font-mono text-emerald-300 break-words">
                      Reference: {d.reference_answer_text ?? String(d.reference_answer)}
                    </div>
                    {d.question_type === "trend_direction" && d.rationale && (
                      <div className="rounded bg-lab-bg/80 px-2.5 py-1.5 text-[11px] text-lab-muted border border-lab-border/70 break-words">
                        <span className="font-mono text-[10px] text-lab-blueBright uppercase">
                          How the reference is defined:{" "}
                        </span>
                        {d.rationale}
                      </div>
                    )}
                    <div className="space-y-1.5 border-t border-lab-border/70 pt-2">
                      {(Array.isArray(d.predictions)
                        ? d.predictions
                        : Object.entries(d.predictions).map(([model, val]) => ({ model, ...val }))
                      ).map((p, idx) => (
                        <div
                          key={p.model ?? String(idx)}
                          className="rounded bg-lab-bg px-2.5 py-1.5 text-[11px] font-mono min-w-0 overflow-hidden"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-slate-200 truncate">{p.model}</span>
                            <span
                              className={`shrink-0 max-w-[60%] truncate ${
                                p.is_correct ? "text-emerald-300" : "text-lab-orangeBright"
                              }`}
                            >
                              {p.is_correct ? "PASS" : "FAIL"}:{" "}
                              {p.parsed_answer_text ?? String(p.parsed_answer ?? "parse_failed")}
                            </span>
                          </div>
                          {p.brief_reason && <TruncatedReason text={p.brief_reason} maxChars={160} />}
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
                <span className="font-mono text-xs text-lab-muted">Real recurring weaknesses</span>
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

          {/* Grouped Failure Gallery with filters + pagination */}
          <div className="space-y-4">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <h3 className="font-display text-lg font-semibold text-white">
                  Failure Gallery (Grouped by Task)
                </h3>
                <p className="font-mono text-xs text-lab-muted mt-0.5" aria-live="polite">
                  Showing {galleryItems.length} of {galleryTotal} documented failures
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Filter failures by model"
                  value={failModelFilter}
                  onChange={(e) => {
                    const nextM = e.target.value;
                    setFailModelFilter(nextM);
                    setGalleryUserFiltered(true);
                    void fetchFilteredFailures(selectedSplit, nextM, failQTypeFilter, 0, false);
                  }}
                  className="rounded-lg border border-lab-border bg-lab-surface px-2.5 py-1.5 text-xs font-mono text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
                >
                  <option value="">All models</option>
                  {[...comparedNames, ...probeNames].map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Filter failures by question type"
                  value={failQTypeFilter}
                  onChange={(e) => {
                    const nextQ = e.target.value;
                    setFailQTypeFilter(nextQ);
                    setGalleryUserFiltered(true);
                    void fetchFilteredFailures(selectedSplit, failModelFilter, nextQ, 0, false);
                  }}
                  className="rounded-lg border border-lab-border bg-lab-surface px-2.5 py-1.5 text-xs font-mono text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
                >
                  <option value="">All question types</option>
                  {(meta?.question_types ?? Object.keys(summary.dataset.by_question_type ?? {})).map(
                    (qt) => (
                      <option key={qt} value={qt}>
                        {qt}
                      </option>
                    )
                  )}
                </select>
              </div>
            </div>

            {galleryItems.length === 0 ? (
              <p className="rounded-xl border border-lab-border bg-lab-surface p-6 text-center text-xs text-lab-muted">
                No failures match the selected filters.
              </p>
            ) : (
              <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
                {galleryItems.map((f) => (
                  <article
                    key={f.task_id}
                    className="min-w-0 overflow-hidden rounded-2xl border border-lab-border bg-lab-surface p-4 space-y-3"
                  >
                    <img
                      src={f.image_url}
                      alt={`${f.chart_type} failure case ${f.task_id}`}
                      width={500}
                      height={320}
                      loading="lazy"
                      className="w-full h-auto rounded-xl bg-white border border-lab-border"
                    />
                    <div className="flex items-center justify-between gap-2 font-mono text-[11px]">
                      <span className="text-lab-blueBright">
                        {f.task_id} {f.split === "hard" ? "• hard" : ""}
                      </span>
                      <span className="text-lab-muted truncate">{f.question_type}</span>
                    </div>
                    <p className="text-xs font-medium text-white line-clamp-2 break-words">{f.question}</p>
                    <div className="rounded-lg bg-lab-bg p-2.5 font-mono text-[11px] space-y-2 border border-lab-border min-w-0 overflow-hidden">
                      <div className="text-emerald-300 font-semibold break-words">
                        Reference: {f.reference_answer_text}
                      </div>
                      {f.question_type === "trend_direction" && f.rationale && (
                        <div className="font-sans text-[11px] text-lab-muted border-t border-lab-border/60 pt-1.5 break-words">
                          <span className="font-mono text-[10px] text-lab-blueBright uppercase">
                            How the reference is defined:{" "}
                          </span>
                          {f.rationale}
                        </div>
                      )}
                      {f.failed_models.map((fm) => (
                        <div key={`fail-${fm.model}`} className="border-t border-lab-border/60 pt-1.5 min-w-0">
                          <div className="text-lab-orangeBright font-semibold break-words">
                            FAIL ({fm.model}): {fm.model_answer_text}
                          </div>
                          {fm.brief_reason && <TruncatedReason text={fm.brief_reason} maxChars={160} />}
                        </div>
                      ))}
                      {f.passed_models.map((pm) => (
                        <div key={`pass-${pm.model}`} className="border-t border-lab-border/60 pt-1.5 min-w-0">
                          <div className="text-slate-300 break-words">
                            PASS ({pm.model}): {pm.model_answer_text}
                          </div>
                          {pm.brief_reason && <TruncatedReason text={pm.brief_reason} maxChars={160} />}
                        </div>
                      ))}
                    </div>
                  </article>
                ))}
              </div>
            )}

            {galleryItems.length < galleryTotal && (
              <div className="flex justify-center pt-2">
                <LabButton
                  type="button"
                  variant="secondary"
                  disabled={galleryLoading}
                  onClick={() => {
                    setGalleryUserFiltered(true);
                    void fetchFilteredFailures(
                      selectedSplit,
                      failModelFilter,
                      failQTypeFilter,
                      galleryItems.length,
                      true
                    );
                  }}
                >
                  {galleryLoading ? "Loading more failures…" : "Load more failures"}
                </LabButton>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
};
