import React, { useEffect, useRef, useState } from "react";
import { CheckCircle2, Clock, Sparkles, Wand2, XCircle } from "lucide-react";
import { ApiError, apiClient } from "../api/client";
import type { EvaluateOneResponse, GenerateTaskResponse, MetaResponse } from "../types/api";
import { LabButton } from "./InteractiveEffects";

interface LiveLabProps {
  meta: MetaResponse | null;
}

export const LiveLab: React.FC<LiveLabProps> = ({ meta }) => {
  const [chartType, setChartType] = useState("");
  const [questionType, setQuestionType] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [seedInput, setSeedInput] = useState("202699");

  const [generated, setGenerated] = useState<GenerateTaskResponse | null>(null);
  const [genLoading, setGenLoading] = useState(false);
  const [genError, setGenError] = useState<string | null>(null);

  const [evalRes, setEvalRes] = useState<EvaluateOneResponse | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [evalElapsedMs, setEvalElapsedMs] = useState(0);
  const [evalError, setEvalError] = useState<string | null>(null);

  const genAbortRef = useRef<AbortController | null>(null);
  const genReqIdRef = useRef(0);

  useEffect(() => {
    return () => {
      genAbortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    if (!evalLoading) {
      setEvalElapsedMs(0);
      return;
    }
    const start = performance.now();
    const timer = window.setInterval(() => {
      setEvalElapsedMs(performance.now() - start);
    }, 100);
    return () => window.clearInterval(timer);
  }, [evalLoading]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    genAbortRef.current?.abort();
    const controller = new AbortController();
    genAbortRef.current = controller;
    const reqId = ++genReqIdRef.current;

    // Immediately clear stale task/image/eval output while synthesizing the new task
    setGenerated(null);
    setEvalRes(null);
    setEvalError(null);
    setGenError(null);
    setGenLoading(true);

    const parsedSeed = Number.parseInt(seedInput.trim(), 10);
    try {
      const res = await apiClient.generateTask(
        {
          seed: Number.isFinite(parsedSeed) && parsedSeed > 0 ? parsedSeed : undefined,
          chart_type: chartType || undefined,
          question_type: questionType || undefined,
          difficulty: difficulty || undefined,
        },
        controller.signal
      );
      if (reqId !== genReqIdRef.current) return;
      setGenerated(res);
    } catch (err: unknown) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (reqId !== genReqIdRef.current) return;
      setGenError(err instanceof Error ? err.message : "Failed to generate verified task.");
    } finally {
      if (reqId === genReqIdRef.current) {
        setGenLoading(false);
      }
    }
  };

  const handleEvaluateLive = async () => {
    if (!generated) return;
    setEvalLoading(true);
    setEvalError(null);
    try {
      const res = await apiClient.evaluateOne(generated.task.task_id);
      setEvalRes(res);
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 429) {
        setEvalError(`Quota guard active (429): ${err.message}`);
      } else {
        setEvalError(err instanceof Error ? err.message : "Live evaluation failed.");
      }
    } finally {
      setEvalLoading(false);
    }
  };

  const task = generated?.task;

  return (
    <section
      id="lab"
      className="border-y border-lab-border/70 bg-lab-surface/60 py-12 sm:py-14"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-lab-orangeBright">
              Interactive Generator &amp; Verifier
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
              Live Lab
            </h2>
          </div>
          {meta && (
            <span className="font-mono text-xs text-lab-muted">
              Daily live eval cap remaining:{" "}
              <strong className="text-white">
                {evalRes ? evalRes.remaining_daily_quota : meta.live_eval_remaining}
              </strong>
            </span>
          )}
        </div>

        <form
          onSubmit={handleGenerate}
          className="mt-6 grid gap-3 rounded-2xl border border-lab-border bg-lab-card p-4 sm:grid-cols-2 lg:grid-cols-5 items-end"
        >
          <div>
            <label htmlFor="lab-chart" className="block text-xs font-medium text-lab-muted mb-1">
              Chart Type
            </label>
            <select
              id="lab-chart"
              value={chartType}
              onChange={(e) => setChartType(e.target.value)}
              className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <option value="">Auto (random)</option>
              {(meta?.chart_types ?? []).map((ct) => (
                <option key={ct} value={ct}>
                  {ct}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="lab-question" className="block text-xs font-medium text-lab-muted mb-1">
              Question Type
            </label>
            <select
              id="lab-question"
              value={questionType}
              onChange={(e) => setQuestionType(e.target.value)}
              className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <option value="">Auto (compatible)</option>
              {(meta?.question_types ?? []).map((qt) => (
                <option key={qt} value={qt}>
                  {qt}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="lab-difficulty" className="block text-xs font-medium text-lab-muted mb-1">
              Difficulty
            </label>
            <select
              id="lab-difficulty"
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            >
              <option value="">Auto</option>
              {(meta?.difficulties ?? []).map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="lab-seed" className="block text-xs font-medium text-lab-muted mb-1">
              Seed
            </label>
            <input
              id="lab-seed"
              type="number"
              min={1}
              max={2147483647}
              value={seedInput}
              onChange={(e) => setSeedInput(e.target.value)}
              className="w-full rounded-lg border border-lab-border bg-lab-bg px-3 py-2 font-mono text-xs text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
            />
          </div>

          <LabButton type="submit" variant="primary" aria-busy={genLoading}>
            <Wand2 className="h-4 w-4" aria-hidden="true" />
            {genLoading ? "Synthesizing…" : "Generate & Verify"}
          </LabButton>
        </form>

        {genError && (
          <div className="mt-4 rounded-xl border border-lab-orange/40 bg-lab-card p-4 text-sm text-lab-orangeBright">
            {genError}
          </div>
        )}

        {genLoading && (
          <div className="mt-6 grid gap-6 lg:grid-cols-12 lg:items-start" aria-busy="true">
            <div className="lg:col-span-7 rounded-2xl border border-lab-border bg-lab-card p-4">
              <div className="aspect-[1000/640] w-full rounded-xl bg-lab-surface animate-pulse flex items-center justify-center font-mono text-xs text-lab-muted">
                Synthesizing chart pixels &amp; running 5 verification gates…
              </div>
            </div>
            <div className="lg:col-span-5 rounded-2xl border border-lab-border bg-lab-card p-5 h-56 animate-pulse" />
          </div>
        )}

        {task && generated && (
          <div className="mt-6 grid gap-6 lg:grid-cols-12 lg:items-start">
            <div className="lg:col-span-7 rounded-2xl border border-lab-border bg-lab-card p-4 min-w-0">
              <img
                key={`${task.task_id}-${generated.spec_hash ?? task.spec_hash}`}
                src={generated.image_url}
                alt={task.alt_text}
                width={1000}
                height={640}
                className="w-full h-auto rounded-xl bg-white"
              />
              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 px-1 font-mono text-[11px] text-lab-muted">
                <span>
                  {task.chart_type} • {task.spec.title}
                </span>
                <span>hash: {task.spec_hash}</span>
              </div>
            </div>

            <div className="lg:col-span-5 space-y-4 min-w-0">
              <div className="rounded-2xl border border-lab-border bg-lab-card p-5 space-y-3">
                <div className="flex items-center justify-between font-mono text-xs">
                  <span className="text-lab-blueBright">{task.task_id}</span>
                  <span className="text-emerald-300">{task.verification.verification_tier}</span>
                </div>
                <p className="text-base font-medium text-white break-words">{task.question}</p>
                {task.choices.length > 0 && (
                  <ul className="space-y-1 font-mono text-xs text-lab-muted">
                    {task.choices.map((c) => (
                      <li key={c.label}>
                        <strong className="text-white">{c.label}.</strong> {c.text}
                      </li>
                    ))}
                  </ul>
                )}
                <div className="rounded-xl bg-lab-bg border border-lab-border p-3 text-xs space-y-1">
                  <div className="font-mono text-emerald-300">
                    Reference: {String(task.reference_answer)}
                    {task.tolerance !== null ? ` (±${task.tolerance})` : ""}
                  </div>
                  {task.question_type === "trend_direction" && (
                    <div className="font-mono text-[10px] uppercase tracking-wide text-lab-blueBright">
                      How the reference is defined
                    </div>
                  )}
                  <p className="text-lab-muted break-words">{task.rationale}</p>
                </div>
              </div>

              <div className="rounded-2xl border border-lab-border bg-lab-card p-5 space-y-2.5">
                <div className="font-mono text-xs font-semibold text-white">
                  Live Verification Checklist
                </div>
                {(
                  [
                    ["render_fidelity", task.verification.render_fidelity],
                    ["answer_recomputed", task.verification.answer_recomputed],
                    ["differential_check", task.verification.differential_check],
                    ["uniqueness_and_margin", task.verification.uniqueness_and_margin],
                    ...(task.verification.name_color_consistency
                      ? ([["name_color_consistency", task.verification.name_color_consistency]] as const)
                      : []),
                  ] as const
                ).map(([name, chk]) => (
                  <div key={name} className="flex items-start gap-2 text-xs">
                    {chk.passed ? (
                      <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="h-4 w-4 text-lab-orangeBright shrink-0 mt-0.5" />
                    )}
                    <div>
                      <div className="font-mono text-white">{name}</div>
                      <div className="text-lab-muted">{chk.detail}</div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="rounded-2xl border border-lab-border bg-lab-card p-5 space-y-3" aria-live="polite">
                <LabButton
                  type="button"
                  variant="secondary"
                  className="w-full"
                  disabled={evalLoading}
                  onClick={handleEvaluateLive}
                >
                  {evalLoading ? (
                    <Clock className="h-4 w-4 text-lab-orangeBright animate-spin" aria-hidden="true" />
                  ) : (
                    <Sparkles className="h-4 w-4 text-lab-orangeBright" aria-hidden="true" />
                  )}
                  {evalLoading
                    ? `Querying Gemini… ${(evalElapsedMs / 1000).toFixed(1)}s`
                    : "Ask Gemini live"}
                </LabButton>

                {evalLoading && (
                  <p className="font-mono text-[11px] text-lab-muted text-center">
                    Elapsed: {(evalElapsedMs / 1000).toFixed(1)}s — awaiting multimodal JSON response
                  </p>
                )}

                {evalError && <p className="text-xs text-lab-orangeBright">{evalError}</p>}

                {evalRes && (
                  <div className="rounded-xl border border-lab-border bg-lab-bg p-3.5 text-xs space-y-1.5 font-mono">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-lab-blueBright">
                        Answered by: <strong className="text-white">{evalRes.answered_by_model ?? evalRes.model}</strong> ({evalRes.source})
                      </span>
                      <span className={evalRes.is_correct ? "text-emerald-300" : "text-lab-orangeBright"}>
                        {evalRes.is_correct ? "CORRECT" : "INCORRECT"}
                      </span>
                    </div>
                    <div className="text-white">
                      Model: {String(evalRes.parsed_answer ?? "parse_failed")} | Ref:{" "}
                      {String(evalRes.reference_answer)}
                    </div>
                    <div className="text-lab-muted">Latency: {evalRes.latency_ms.toFixed(0)} ms</div>
                    {evalRes.note && <div className="text-lab-orangeBright">{evalRes.note}</div>}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
        {!task && !genLoading && !genError && (
          <p className="mt-3 font-mono text-xs text-lab-muted">
            Click <strong className="text-white">Generate &amp; Verify</strong> above to render a
            fresh deterministic chart, re-read its plotted values from the PNG pixels, and run a
            live Gemini comparison.
          </p>
        )}
      </div>
    </section>
  );
};
