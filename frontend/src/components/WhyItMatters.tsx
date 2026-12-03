import React from "react";
import { AlertTriangle, FileWarning, ShieldAlert } from "lucide-react";

const RISK_CARDS = [
  {
    icon: AlertTriangle,
    accent: "text-lab-orangeBright",
    title: "Silent Budget & Financial Misreads",
    body: "When an AI analyst copilot reads a truncated y-axis or dual-axis chart wrong, a 14% drop looks like growth—and the prose sounds completely confident.",
  },
  {
    icon: FileWarning,
    accent: "text-lab-blueBright",
    title: "Hospital & Grid Dispatch Errors",
    body: "Clinical ward occupancy and power-grid load charts rely on dense categories and threshold lines. Guessing from prior text instead of pixels risks wrong staffing.",
  },
  {
    icon: ShieldAlert,
    accent: "text-emerald-400",
    title: "Text Priors Masquerading as Vision",
    body: "Standard chart benchmarks often leak answers in titles or wording. PixelProof pairs misleading headlines with text-only controls to isolate true visual grounding.",
  },
];

export const WhyItMatters: React.FC = () => {
  return (
    <section id="why" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20">
      <div className="max-w-2xl">
        <p className="font-mono text-xs uppercase tracking-widest text-lab-orangeBright">
          Application Domain
        </p>
        <h2 className="mt-2 font-display text-2xl font-bold text-white sm:text-3xl">
          Why chart misreads break real-world analyst copilots
        </h2>
      </div>

      <div className="mt-8 grid gap-6 md:grid-cols-3">
        {RISK_CARDS.map((card) => {
          const Icon = card.icon;
          return (
            <article
              key={card.title}
              className="rounded-2xl border border-lab-border bg-lab-surface p-6 transition-transform duration-200 hover:-translate-y-1 hover:border-lab-blue/50"
            >
              <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-lab-card border border-lab-border">
                <Icon className={`h-5 w-5 ${card.accent}`} aria-hidden="true" />
              </div>
              <h3 className="mt-4 font-display text-lg font-semibold text-white">{card.title}</h3>
              <p className="mt-2 text-sm text-lab-muted leading-relaxed">{card.body}</p>
            </article>
          );
        })}
      </div>
    </section>
  );
};
