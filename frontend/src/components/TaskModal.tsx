import React, { useEffect, useRef } from "react";
import { CheckCircle2, ChevronLeft, ChevronRight, X, XCircle } from "lucide-react";
import type { TaskDetailResponse } from "../types/api";

interface TaskModalProps {
  detail: TaskDetailResponse | null;
  loading: boolean;
  error: string | null;
  onClose: () => void;
  onNavigate: (direction: -1 | 1) => void;
  hasPrev: boolean;
  hasNext: boolean;
}

export const TaskModal: React.FC<TaskModalProps> = ({
  detail,
  loading,
  error,
  onClose,
  onNavigate,
  hasPrev,
  hasNext,
}) => {
  const dialogRef = useRef<HTMLDivElement | null>(null);
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    const prevFocus = document.activeElement as HTMLElement | null;
    closeBtnRef.current?.focus();

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        onClose();
        return;
      }
      if (e.key === "ArrowLeft" && hasPrev) {
        e.preventDefault();
        onNavigate(-1);
        return;
      }
      if (e.key === "ArrowRight" && hasNext) {
        e.preventDefault();
        onNavigate(1);
        return;
      }
      if (e.key === "Tab" && dialogRef.current) {
        const focusable = dialogRef.current.querySelectorAll<HTMLElement>(
          'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
        );
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      prevFocus?.focus?.();
    };
  }, [onClose, onNavigate, hasPrev, hasNext]);

  const task = detail?.task;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-3 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-labelledby="task-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        ref={dialogRef}
        className="relative max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-2xl border border-lab-border bg-lab-surface p-5 sm:p-7 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4 border-b border-lab-border pb-4">
          <div>
            <h3 id="task-modal-title" className="font-display text-lg font-bold text-white">
              {task ? `${task.task_id} — ${task.spec.title}` : "Task Inspection"}
            </h3>
            {task && (
              <p className="mt-1 font-mono text-xs text-lab-muted">
                {task.split ?? "standard"} • {task.chart_type} • {task.question_type} •{" "}
                {task.difficulty} • tier:{" "}
                <span className="text-emerald-300">{task.verification.verification_tier}</span>
              </p>
            )}
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={!hasPrev}
              onClick={() => onNavigate(-1)}
              aria-label="Previous task"
              className="rounded-lg border border-lab-border bg-lab-card p-2 text-lab-muted hover:text-white disabled:opacity-35 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              disabled={!hasNext}
              onClick={() => onNavigate(1)}
              aria-label="Next task"
              className="rounded-lg border border-lab-border bg-lab-card p-2 text-lab-muted hover:text-white disabled:opacity-35 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
            <button
              ref={closeBtnRef}
              type="button"
              onClick={onClose}
              aria-label="Close modal"
              className="rounded-lg border border-lab-border bg-lab-card p-2 text-lab-muted hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {loading && <div className="py-12 text-center text-sm text-lab-muted">Loading task details…</div>}
        {error && <div className="py-8 text-center text-sm text-lab-orangeBright">{error}</div>}

        {task && !loading && (
          <div className="mt-5 grid gap-6 lg:grid-cols-12 lg:items-start">
            <div className="lg:col-span-7 space-y-4 min-w-0">
              <img
                src={detail.image_url}
                alt={task.alt_text}
                width={1000}
                height={640}
                className="w-full h-auto rounded-xl border border-lab-border bg-white"
              />
              {task.visual_challenges.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {task.visual_challenges.map((c) => (
                    <span
                      key={c}
                      className="rounded-md border border-lab-orange/40 bg-lab-orange/15 px-2 py-0.5 font-mono text-[11px] text-lab-orangeBright"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="lg:col-span-5 space-y-4">
              <div className="rounded-xl border border-lab-border bg-lab-card p-4 space-y-2">
                <div className="font-mono text-xs text-lab-blueBright">Question</div>
                <p className="text-sm font-medium text-white">{task.question}</p>
                {task.choices.length > 0 && (
                  <ul className="mt-2 space-y-1 text-xs text-lab-muted font-mono">
                    {task.choices.map((ch) => (
                      <li key={ch.label}>
                        <span className="text-white">{ch.label}.</span> {ch.text}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-4 space-y-1.5">
                <div className="font-mono text-xs text-emerald-300">
                  Reference Answer: {String(task.reference_answer)}
                  {task.tolerance !== null ? ` (±${task.tolerance})` : ""}
                </div>
                {task.question_type === "trend_direction" && (
                  <div className="font-mono text-[10px] uppercase tracking-wide text-lab-blueBright">
                    How the reference is defined
                    {task.chart_type === "scatter"
                      ? " (normalized slope > 0.35 Positive, < -0.35 Negative, else Mixed)"
                      : ""}
                  </div>
                )}
                <p className="text-xs text-slate-300 leading-relaxed break-words">{task.rationale}</p>
              </div>

              <div className="rounded-xl border border-lab-border bg-lab-card p-4 space-y-2">
                <div className="flex items-center justify-between font-mono text-xs text-white">
                  <span>Independent Verification</span>
                  {task.verification.max_pixel_error_ratio !== null && (
                    <span className="text-emerald-300">
                      px err: {(task.verification.max_pixel_error_ratio * 100).toFixed(2)}%
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-2 gap-1.5 text-[11px] font-mono">
                  {(
                    [
                      ["render_fidelity", task.verification.render_fidelity],
                      ["answer_recomputed", task.verification.answer_recomputed],
                      ["differential_check", task.verification.differential_check],
                      ["uniqueness_margin", task.verification.uniqueness_and_margin],
                      ...(task.verification.name_color_consistency
                        ? ([["name_color_ok", task.verification.name_color_consistency]] as const)
                        : []),
                    ] as const
                  ).map(([label, chk]) => (
                    <div key={label} className="flex items-center gap-1 text-slate-200">
                      {chk.passed ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
                      ) : (
                        <XCircle className="h-3.5 w-3.5 text-lab-orangeBright shrink-0" />
                      )}
                      <span className="truncate">{label}</span>
                    </div>
                  ))}
                </div>
                {task.verification.text_only_control && (
                  <p className="text-[11px] font-mono text-lab-muted pt-1 border-t border-lab-border">
                    {task.verification.text_only_control.detail}
                  </p>
                )}
              </div>

              <div className="rounded-xl border border-lab-border bg-lab-card p-4 space-y-2">
                <div className="font-mono text-xs text-lab-blueBright">Model Results</div>
                {detail.model_results.length === 0 ? (
                  <p className="text-xs text-lab-muted">No stored model predictions for this task.</p>
                ) : (
                  <div className="space-y-2">
                    {detail.model_results.map((m) => (
                      <div
                        key={m.model}
                        className="flex items-center justify-between rounded-lg bg-lab-bg px-3 py-2 text-xs font-mono"
                      >
                        <div>
                          <div className="text-white">{m.model}</div>
                          <div className="text-lab-muted">
                            ans: {String(m.parsed_answer ?? "parse_failed")}
                          </div>
                        </div>
                        <span className={m.is_correct ? "text-emerald-300" : "text-lab-orangeBright"}>
                          {m.is_correct ? "PASS" : "FAIL"}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
