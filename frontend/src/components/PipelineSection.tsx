import React, { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { CheckCircle2, XCircle } from "lucide-react";
import { usePrefersReducedMotion } from "../hooks/usePrefersReducedMotion";
import type { TaskDetailResponse } from "../types/api";

gsap.registerPlugin(ScrollTrigger);

interface PipelineSectionProps {
  sampleTask: TaskDetailResponse | null;
}

const STEPS = [
  { key: "spec", title: "1. Spec", subtitle: "Deterministic ChartSpec JSON" },
  { key: "render", title: "2. Render", subtitle: "Fixed-seed Agg PNG raster" },
  { key: "question", title: "3. Question", subtitle: "Pure spec-derived answer & rationale" },
  { key: "verify", title: "4. Verify", subtitle: "Pixel re-read, differential & name-color gates" },
  { key: "evaluate", title: "5. Evaluate", subtitle: "Model prediction vs provable truth" },
] as const;

export const PipelineSection: React.FC<PipelineSectionProps> = ({ sampleTask }) => {
  const reducedMotion = usePrefersReducedMotion();
  const containerRef = useRef<HTMLElement | null>(null);
  const [activeStep, setActiveStep] = useState(0);

  // Advance stages smoothly on scroll through section without ScrollTrigger pin gaps
  useEffect(() => {
    if (reducedMotion || !containerRef.current) return;
    const ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: containerRef.current,
        start: "top 65%",
        end: "bottom 35%",
        scrub: true,
        onUpdate: (self) => {
          const next = Math.min(4, Math.floor(self.progress * 5));
          setActiveStep(next);
        },
      });
    }, containerRef);
    return () => ctx.revert();
  }, [reducedMotion]);

  const task = sampleTask?.task;
  const preds = sampleTask?.model_results ?? [];

  return (
    <section
      id="pipeline"
      ref={containerRef}
      className="border-y border-lab-border/70 bg-lab-surface/60 py-14 sm:py-20"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-lab-blueBright">
              Scroll-Driven Architecture
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
              Five deterministic stages from Spec to Model Verdict
            </h2>
          </div>
          {task && (
            <span className="font-mono text-xs text-lab-muted">
              Live trace task: <strong className="text-white">{task.task_id}</strong>
            </span>
          )}
        </div>

        <div className="mt-8 grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-4 space-y-2.5" role="tablist" aria-label="Pipeline stages">
            {STEPS.map((st, idx) => {
              const isActive = activeStep === idx;
              return (
                <button
                  key={st.key}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  onClick={() => setActiveStep(idx)}
                  className={`w-full text-left rounded-xl border px-4 py-3 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright ${
                    isActive
                      ? "border-lab-blue bg-lab-blue/15 text-white"
                      : "border-lab-border bg-lab-card/60 text-lab-muted hover:text-white"
                  }`}
                >
                  <div className="font-display text-sm font-semibold">{st.title}</div>
                  <div className="text-xs opacity-80 mt-0.5">{st.subtitle}</div>
                </button>
              );
            })}
          </div>

          <div className="lg:col-span-8 rounded-2xl border border-lab-border bg-lab-card p-6 min-h-[340px] flex flex-col justify-between">
            {!task ? (
              <div className="space-y-4">
                <div className="font-mono text-xs text-lab-blueBright">
                  Stage Preview • {STEPS[activeStep]?.title}
                </div>
                <div className="rounded-xl bg-lab-bg p-4 border border-lab-border space-y-2 text-xs font-mono text-slate-300">
                  <div>{STEPS[activeStep]?.subtitle}</div>
                  <div className="text-lab-muted">
                    Fetching live verified trace from <code className="text-white">/api/tasks</code>…
                  </div>
                </div>
              </div>
            ) : activeStep === 0 ? (
              <div className="space-y-3">
                <div className="font-mono text-xs text-lab-blueBright">
                  ChartSpec (Single Source of Truth)
                </div>
                <pre className="overflow-x-auto rounded-xl bg-lab-bg p-4 font-mono text-xs text-slate-200 border border-lab-border">
                  {JSON.stringify(
                    {
                      task_id: task.task_id,
                      seed: task.seed,
                      spec_hash: task.spec_hash,
                      chart_type: task.chart_type,
                      domain: task.spec.domain,
                      units: task.spec.units,
                      categories: task.spec.categories.slice(0, 5),
                      challenges: task.visual_challenges,
                    },
                    null,
                    2
                  )}
                </pre>
              </div>
            ) : activeStep === 1 ? (
              <div className="space-y-3">
                <div className="font-mono text-xs text-lab-blueBright">
                  Deterministic Agg PNG Output
                </div>
                <img
                  src={sampleTask.image_url}
                  alt={task.alt_text}
                  width={500}
                  height={320}
                  className="max-h-72 w-auto rounded-xl bg-white mx-auto border border-lab-border"
                />
              </div>
            ) : activeStep === 2 ? (
              <div className="space-y-4">
                <div className="font-mono text-xs text-lab-orangeBright">
                  {task.question_type} • {task.answer_type} • {task.difficulty}
                </div>
                <p className="text-lg font-medium text-white">{task.question}</p>
                <div className="rounded-xl bg-lab-bg border border-lab-border p-4 space-y-2">
                  <div className="text-xs font-mono text-emerald-300">
                    Provable Reference Answer: {String(task.reference_answer)}
                    {task.tolerance !== null ? ` (±${task.tolerance})` : ""}
                  </div>
                  <p className="text-xs text-lab-muted">{task.rationale}</p>
                </div>
              </div>
            ) : activeStep === 3 ? (
              <div className="space-y-3">
                <div className="font-mono text-xs text-emerald-300">
                  Independent Verification ({task.verification.verification_tier})
                </div>
                <div className="grid gap-2.5 sm:grid-cols-2">
                  {[
                    ["render_fidelity", task.verification.render_fidelity],
                    ["answer_recomputed", task.verification.answer_recomputed],
                    ["differential_check", task.verification.differential_check],
                    ["uniqueness_and_margin", task.verification.uniqueness_and_margin],
                    ...(task.verification.name_color_consistency
                      ? ([["name_color_consistency", task.verification.name_color_consistency]] as const)
                      : []),
                  ].map(([name, chk]) => {
                    const check = typeof chk === "string" ? null : chk;
                    if (!check) return null;
                    return (
                      <div
                        key={String(name)}
                        className="rounded-xl border border-lab-border bg-lab-bg p-3 text-xs"
                      >
                        <div className="flex items-center gap-1.5 font-mono font-semibold text-white">
                          <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
                          {String(name)}
                        </div>
                        <p className="mt-1 text-lab-muted">{check.detail}</p>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="font-mono text-xs text-lab-blueBright">
                  Evaluated Model Predictions vs Reference ({String(task.reference_answer)})
                </div>
                {preds.length === 0 ? (
                  <p className="text-sm text-lab-muted">
                    No stored model predictions for this task yet. Run live evaluation in the Lab below.
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {preds.map((p) => (
                      <div
                        key={p.model}
                        className="flex items-center justify-between rounded-xl border border-lab-border bg-lab-bg px-4 py-3 text-sm"
                      >
                        <div>
                          <div className="font-mono text-xs text-white">{p.model}</div>
                          <div className="text-xs text-lab-muted mt-0.5">
                            Parsed: {String(p.parsed_answer ?? "parse_failed")} ({p.latency_ms.toFixed(0)} ms)
                          </div>
                        </div>
                        {p.is_correct ? (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-300">
                            <CheckCircle2 className="h-4 w-4" aria-hidden="true" /> Correct
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-xs font-semibold text-lab-orangeBright">
                            <XCircle className="h-4 w-4" aria-hidden="true" /> Incorrect
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
};
