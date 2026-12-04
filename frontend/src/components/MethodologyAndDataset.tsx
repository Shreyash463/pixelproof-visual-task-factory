import React from "react";
import { Download, ExternalLink, Lock, ShieldCheck } from "lucide-react";
import type { SummaryResponse } from "../types/api";

interface MethodologyProps {
  summary: SummaryResponse | null;
}

const BRIEF_MAPPING = [
  {
    req: "Image family & domain",
    impl: "6 business/operations chart types (bar, grouped, stacked, line, pie/donut, scatter) across finance, healthcare ops, energy, retail, agriculture, and Indian-context reports.",
  },
  {
    req: "Visual grounding required",
    impl: "13 composable visual challenges including truncated y-axes, dual axes, log scales, similar colors, JPEG noise, and misleading titles that contradict the chart data.",
  },
  {
    req: "Independent answer verification",
    impl: "Five deterministic gates: (1) non-ML pixel checker that re-reads plotted values directly from the PNG image, (2) recomputing answers from pixel-recovered values, (3) a separate differential answer solver, (4) uniqueness/margin checks, and (5) name_color_consistency checks.",
  },
  {
    req: "Text-only control baseline",
    impl: "Every task is tested on the primary model without the image and compared against random-guessing chance, splitting overall accuracy from the image-required core.",
  },
];

export const MethodologyAndDataset: React.FC<MethodologyProps> = ({ summary }) => {
  const totalTasks = summary?.dataset.total_tasks ?? 0;

  return (
    <>
      <section
        id="methodology"
        className="border-t border-lab-border/70 bg-lab-surface/60 py-16 sm:py-20"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="max-w-2xl">
            <p className="font-mono text-xs uppercase tracking-widest text-lab-orangeBright">
              Verification Without Circularity
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-white sm:text-3xl">
              How reference answers are established independently
            </h2>
          </div>

          <div className="mt-8 grid gap-5 md:grid-cols-2">
            {BRIEF_MAPPING.map((item) => (
              <div
                key={item.req}
                className="rounded-2xl border border-lab-border bg-lab-card p-6 space-y-2"
              >
                <div className="flex items-center gap-2 font-display text-base font-semibold text-white">
                  <ShieldCheck className="h-4 w-4 text-emerald-400 shrink-0" aria-hidden="true" />
                  {item.req}
                </div>
                <p className="text-sm text-lab-muted leading-relaxed">{item.impl}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="dataset" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="rounded-3xl border border-lab-border bg-gradient-to-br from-lab-surface to-lab-card p-7 sm:p-10 grid gap-8 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-8 space-y-3">
            <p className="font-mono text-xs uppercase tracking-widest text-lab-blueBright">
              Open Artifact Bundle
            </p>
            <h2 className="font-display text-2xl font-bold text-white sm:text-3xl">
              Download the PixelProof Dataset &amp; Verification Reports
            </h2>
            <p className="text-sm text-lab-muted leading-relaxed max-w-2xl">
              Includes <code className="font-mono text-slate-200">tasks.jsonl</code> ({totalTasks}{" "}
              tasks with full <code className="font-mono">ChartSpec</code>, rationale, and
              verification checks), rendered chart PNGs,{" "}
              <code className="font-mono">validation_report.json</code>, and{" "}
              <code className="font-mono">summary.json</code>. MIT Licensed.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2 font-mono text-xs text-lab-muted">
              <span className="inline-flex items-center gap-1.5">
                <Lock className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
                Zero secrets • Reproducible seed
              </span>
              <a
                href="https://github.com/Shreyash463/pixelproof-visual-task-factory"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-lab-blueBright hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright rounded"
              >
                GitHub Repository
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </div>
          </div>

          <div className="lg:col-span-4 flex lg:justify-end">
            <a
              href="/api/dataset/download"
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-lab-orange hover:bg-orange-500 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-orange-950/40 transition-transform duration-150 hover:-translate-y-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-orangeBright"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Download Dataset (.zip)
            </a>
          </div>
        </div>
      </section>

      <footer className="border-t border-lab-border/80 bg-lab-bg py-8">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6 text-xs text-lab-muted">
          <div>
            <strong className="text-white font-display">PixelProof</strong> — Synthetic charts.
            Provable answers. Real model failures. • MIT License © 2026 Shreyash Dixit
          </div>
          <div className="font-mono">Innodata AI Hackathon 2026 • Track 2: Visual Task Factory</div>
        </div>
      </footer>
    </>
  );
};
