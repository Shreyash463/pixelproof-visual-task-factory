import React, { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { apiClient } from "../api/client";
import type { MetaResponse, TaskDetailResponse, TaskSummary } from "../types/api";
import { LabButton } from "./InteractiveEffects";
import { TaskModal } from "./TaskModal";

interface TaskExplorerProps {
  meta: MetaResponse | null;
}

export const TaskExplorer: React.FC<TaskExplorerProps> = ({ meta }) => {
  const [split, setSplit] = useState<string>("");
  const [chartType, setChartType] = useState("");
  const [questionType, setQuestionType] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [challenge, setChallenge] = useState("");
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const limit = 9;

  const [items, setItems] = useState<TaskSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);
  const [modalDetail, setModalDetail] = useState<TaskDetailResponse | null>(null);
  const [modalLoading, setModalLoading] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiClient
      .listTasks({
        split: split || undefined,
        chart_type: chartType || undefined,
        question_type: questionType || undefined,
        difficulty: difficulty || undefined,
        challenge: challenge || undefined,
        q: search.trim() || undefined,
        limit,
        offset,
      })
      .then((res) => {
        if (cancelled) return;
        setItems(res.items);
        setTotal(res.total);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : "Failed to load tasks.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [split, chartType, questionType, difficulty, challenge, search, offset]);

  const openModalAt = (idx: number) => {
    const task = items[idx];
    if (!task) return;
    setSelectedIdx(idx);
    setModalLoading(true);
    setModalError(null);
    apiClient
      .getTaskDetail(task.task_id)
      .then((res) => setModalDetail(res))
      .catch((err: unknown) =>
        setModalError(err instanceof Error ? err.message : "Could not load task detail.")
      )
      .finally(() => setModalLoading(false));
  };

  return (
    <section id="explorer" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-lab-blueBright">
            Verified Corpus
          </p>
          <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
            Task Explorer
          </h2>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex rounded-xl border border-lab-border bg-lab-surface p-1 text-xs font-mono" role="group" aria-label="Dataset split filter">
            {(
              [
                { val: "", label: `All (${meta?.counts.tasks ?? total})` },
                { val: "standard", label: `Standard (${meta?.counts.standard_tasks ?? "—"})` },
                { val: "hard", label: `Hard (${meta?.counts.hard_tasks ?? "—"})` },
              ] as const
            ).map((opt) => {
              const active = split === opt.val;
              return (
                <button
                  key={opt.label}
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    setSplit(opt.val);
                    setOffset(0);
                  }}
                  className={`rounded-lg px-3 py-1.5 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright ${
                    active ? "bg-lab-blue text-white font-semibold" : "text-lab-muted hover:text-white"
                  }`}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>
          <p className="font-mono text-xs text-lab-muted" aria-live="polite">
            Showing {items.length} of {total}
          </p>
        </div>
      </div>

      <div className="mt-6 grid gap-3 rounded-2xl border border-lab-border bg-lab-surface p-4 sm:grid-cols-2 lg:grid-cols-5">
        <div>
          <label htmlFor="filter-chart" className="block text-xs font-medium text-lab-muted mb-1">
            Chart Type
          </label>
          <select
            id="filter-chart"
            value={chartType}
            onChange={(e) => {
              setChartType(e.target.value);
              setOffset(0);
            }}
            className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
          >
            <option value="">All chart types</option>
            {(meta?.chart_types ?? []).map((ct) => (
              <option key={ct} value={ct}>
                {ct}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-question" className="block text-xs font-medium text-lab-muted mb-1">
            Question Type
          </label>
          <select
            id="filter-question"
            value={questionType}
            onChange={(e) => {
              setQuestionType(e.target.value);
              setOffset(0);
            }}
            className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
          >
            <option value="">All question types</option>
            {(meta?.question_types ?? []).map((qt) => (
              <option key={qt} value={qt}>
                {qt}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-difficulty" className="block text-xs font-medium text-lab-muted mb-1">
            Difficulty
          </label>
          <select
            id="filter-difficulty"
            value={difficulty}
            onChange={(e) => {
              setDifficulty(e.target.value);
              setOffset(0);
            }}
            className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
          >
            <option value="">All difficulties</option>
            {(meta?.difficulties ?? []).map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-challenge" className="block text-xs font-medium text-lab-muted mb-1">
            Visual Challenge
          </label>
          <select
            id="filter-challenge"
            value={challenge}
            onChange={(e) => {
              setChallenge(e.target.value);
              setOffset(0);
            }}
            className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
          >
            <option value="">All challenges</option>
            {(meta?.challenges ?? []).map((ch) => (
              <option key={ch} value={ch}>
                {ch}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-search" className="block text-xs font-medium text-lab-muted mb-1">
            Search
          </label>
          <div className="relative">
            <Search
              className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-lab-muted"
              aria-hidden="true"
            />
            <input
              id="filter-search"
              type="search"
              placeholder="Title, domain, id…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setOffset(0);
              }}
              className="w-full rounded-lg border border-lab-border bg-lab-bg pl-8 pr-3 py-2 text-xs text-white placeholder:text-lab-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            />
          </div>
        </div>
      </div>

      {loading ? (
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="h-72 rounded-2xl border border-lab-border bg-lab-surface animate-pulse" />
          ))}
        </div>
      ) : error ? (
        <div className="mt-8 rounded-2xl border border-lab-orange/40 bg-lab-surface p-6 text-sm text-lab-orangeBright">
          {error}
        </div>
      ) : items.length === 0 ? (
        <div className="mt-8 rounded-2xl border border-lab-border bg-lab-surface p-8 text-center text-sm text-lab-muted">
          No tasks match those filters. Reset filters to inspect the full verified corpus.
        </div>
      ) : (
        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((t, idx) => (
            <button
              key={t.task_id}
              type="button"
              onClick={() => openModalAt(idx)}
              className="group text-left rounded-2xl border border-lab-border bg-lab-surface p-3.5 transition-transform duration-200 hover:-translate-y-1 hover:border-lab-blue/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <div className="overflow-hidden rounded-xl border border-lab-border bg-white">
                <img
                  src={t.image_url}
                  alt={`${t.chart_type.replace("_", " ")} chart of ${t.title}`}
                  width={500}
                  height={320}
                  loading="lazy"
                  className="w-full h-auto"
                />
              </div>
              <div className="mt-3 flex items-center justify-between gap-2 font-mono text-[11px]">
                <span className="text-lab-blueBright">{t.task_id}</span>
                <div className="flex items-center gap-1.5">
                  {t.split === "hard" && (
                    <span className="rounded bg-lab-orange/20 px-1.5 py-0.5 text-[10px] text-lab-orangeBright border border-lab-orange/40">
                      hard split
                    </span>
                  )}
                  <span className="rounded bg-lab-card px-2 py-0.5 text-slate-300 border border-lab-border">
                    {t.difficulty}
                  </span>
                </div>
              </div>
              <p className="mt-1.5 text-sm font-medium text-white line-clamp-2">{t.question}</p>
              <div className="mt-2 flex flex-wrap gap-1">
                <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[10px] text-emerald-300">
                  {t.verification_tier}
                </span>
                {t.visual_challenges.slice(0, 2).map((c) => (
                  <span
                    key={c}
                    className="rounded bg-lab-orange/15 px-1.5 py-0.5 font-mono text-[10px] text-lab-orangeBright"
                  >
                    {c}
                  </span>
                ))}
              </div>
            </button>
          ))}
        </div>
      )}

      {total > limit && (
        <div className="mt-8 flex items-center justify-center gap-3">
          <LabButton
            variant="secondary"
            disabled={offset === 0}
            onClick={() => setOffset((o) => Math.max(0, o - limit))}
          >
            Previous
          </LabButton>
          <span className="font-mono text-xs text-lab-muted">
            Page {Math.floor(offset / limit) + 1} / {Math.ceil(total / limit)}
          </span>
          <LabButton
            variant="secondary"
            disabled={offset + limit >= total}
            onClick={() => setOffset((o) => o + limit)}
          >
            Next
          </LabButton>
        </div>
      )}

      {selectedIdx !== null && (
        <TaskModal
          detail={modalDetail}
          loading={modalLoading}
          error={modalError}
          onClose={() => {
            setSelectedIdx(null);
            setModalDetail(null);
          }}
          onNavigate={(dir) => openModalAt(selectedIdx + dir)}
          hasPrev={selectedIdx > 0}
          hasNext={selectedIdx < items.length - 1}
        />
      )}
    </section>
  );
};
