import React, { useEffect, useRef } from "react";
import gsap from "gsap";
import { ArrowRight, BarChart3, CheckCircle2, Cpu } from "lucide-react";
import { usePrefersReducedMotion } from "../hooks/usePrefersReducedMotion";
import type { MetaResponse, TaskSummary } from "../types/api";
import { LabButton } from "./InteractiveEffects";

interface HeroSectionProps {
  meta: MetaResponse | null;
  heroTasks: TaskSummary[];
}

export const HeroSection: React.FC<HeroSectionProps> = ({ meta, heroTasks }) => {
  const reducedMotion = usePrefersReducedMotion();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const stackRef = useRef<HTMLDivElement | null>(null);
  const sectionRef = useRef<HTMLElement | null>(null);
  const countersRef = useRef<HTMLDivElement | null>(null);

  // Lightweight ambient node-grid canvas paused when hidden or offscreen
  useEffect(() => {
    if (reducedMotion || !canvasRef.current || !sectionRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let visible = true;
    let raf = 0;
    let width = 0;
    let height = 0;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);

    const resize = () => {
      if (!sectionRef.current) return;
      width = sectionRef.current.clientWidth;
      height = sectionRef.current.clientHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    const nodes = Array.from({ length: 18 }, (_, i) => ({
      x: ((i * 173) % 100) / 100,
      y: ((i * 257) % 100) / 100,
      phase: i * 0.7,
      accent: i % 3 === 0 ? "249, 115, 22" : "59, 130, 246",
    }));

    const draw = (t: number) => {
      if (!visible || document.hidden) {
        raf = 0;
        return;
      }
      ctx.clearRect(0, 0, width, height);
      const sec = t * 0.001;
      for (const n of nodes) {
        const px = n.x * width + Math.sin(sec * 0.6 + n.phase) * 14;
        const py = n.y * height + Math.cos(sec * 0.5 + n.phase) * 10;
        ctx.beginPath();
        ctx.arc(px, py, 2.2, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${n.accent}, 0.45)`;
        ctx.fill();
      }
      raf = window.requestAnimationFrame(draw);
    };

    const observer = new IntersectionObserver(
      (entries) => {
        visible = Boolean(entries[0]?.isIntersecting);
        if (visible && !raf) raf = window.requestAnimationFrame(draw);
      },
      { threshold: 0.05 }
    );
    observer.observe(sectionRef.current);

    const onVisChange = () => {
      if (!document.hidden && visible && !raf) {
        raf = window.requestAnimationFrame(draw);
      }
    };
    document.addEventListener("visibilitychange", onVisChange);
    window.addEventListener("resize", resize);
    raf = window.requestAnimationFrame(draw);

    return () => {
      if (raf) window.cancelAnimationFrame(raf);
      observer.disconnect();
      document.removeEventListener("visibilitychange", onVisChange);
      window.removeEventListener("resize", resize);
    };
  }, [reducedMotion]);

  // Subtle hero parallax & count-up using transform/opacity only
  useEffect(() => {
    if (reducedMotion || !stackRef.current || !sectionRef.current) return;
    const ctx = gsap.context(() => {
      gsap.to(stackRef.current, {
        y: -26,
        ease: "none",
        scrollTrigger: {
          trigger: sectionRef.current,
          start: "top top",
          end: "bottom top",
          scrub: true,
        },
      });
    }, sectionRef);
    return () => ctx.revert();
  }, [reducedMotion]);

  useEffect(() => {
    if (reducedMotion || !countersRef.current || !meta) return;
    const els = countersRef.current.querySelectorAll<HTMLElement>("[data-countup]");
    els.forEach((el) => {
      const target = Number(el.dataset.countup || "0");
      const obj = { val: 0 };
      gsap.to(obj, {
        val: target,
        duration: 1.0,
        ease: "power2.out",
        onUpdate: () => {
          el.textContent = String(Math.round(obj.val));
        },
      });
    });
  }, [meta, reducedMotion]);

  const scrollTo = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth" });
  };

  return (
    <section
      id="top"
      ref={sectionRef}
      className="relative overflow-hidden border-b border-lab-border/70 lab-grid-bg py-16 sm:py-24"
    >
      <canvas
        ref={canvasRef}
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 h-full w-full"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-24 left-1/3 h-80 w-80 rounded-full bg-lab-blue/10"
      />

      <div className="relative mx-auto grid max-w-7xl gap-12 px-4 sm:px-6 lg:grid-cols-12 lg:items-center">
        <div className="lg:col-span-7 space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-lab-blue/35 bg-lab-surface/90 px-3.5 py-1 text-xs font-mono text-lab-blueBright">
            <span className="h-2 w-2 rounded-full bg-lab-orange" aria-hidden="true" />
            Innodata AI Hackathon 2026 • Track 2: Visual Task Factory
          </div>

          <h1 className="font-display text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl leading-[1.08]">
            We write the questions AI can’t cheat on.
          </h1>

          <p className="max-w-2xl text-base sm:text-lg text-lab-muted leading-relaxed">
            PixelProof generates synthetic business charts with provably correct answers, re-reads
            the plotted values directly from the image pixels with a non-ML checker, and measures
            where frontier multimodal models fail.
          </p>

          <div className="flex flex-wrap items-center gap-4 pt-1">
            <LabButton variant="primary" magnetic onClick={() => scrollTo("lab")}>
              Launch Live Lab
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </LabButton>
            <LabButton variant="secondary" onClick={() => scrollTo("results")}>
              Inspect Model Results
            </LabButton>
          </div>

          <div
            ref={countersRef}
            className="grid grid-cols-3 gap-4 pt-6 border-t border-lab-border/70 max-w-xl"
          >
            <div>
              <div className="flex items-center gap-1.5 text-xs font-medium text-lab-muted">
                <BarChart3 className="h-3.5 w-3.5 text-lab-blueBright" aria-hidden="true" />
                Verified Tasks
              </div>
              <div
                className="mt-1 font-mono text-2xl font-bold text-white"
                data-countup={meta?.counts.tasks ?? 0}
              >
                {meta ? meta.counts.tasks : "—"}
              </div>
              {meta?.counts.hard_tasks ? (
                <div className="font-mono text-[10px] text-lab-muted">
                  {meta.counts.standard_tasks ?? meta.counts.tasks - meta.counts.hard_tasks} std +{" "}
                  {meta.counts.hard_tasks} hard
                </div>
              ) : null}
            </div>
            <div>
              <div className="flex items-center gap-1.5 text-xs font-medium text-lab-muted">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
                Checks Passed
              </div>
              <div
                className="mt-1 font-mono text-2xl font-bold text-white"
                data-countup={meta?.counts.verified_checks_total ?? 0}
              >
                {meta ? meta.counts.verified_checks_total : "—"}
              </div>
            </div>
            <div>
              <div className="flex items-center gap-1.5 text-xs font-medium text-lab-muted">
                <Cpu className="h-3.5 w-3.5 text-lab-orangeBright" aria-hidden="true" />
                Models Compared
              </div>
              <div
                className="mt-1 font-mono text-2xl font-bold text-white"
                data-countup={meta?.counts.models_compared ?? meta?.counts.models_evaluated ?? 0}
              >
                {meta ? (meta.counts.models_compared ?? meta.counts.models_evaluated) : "—"}
              </div>
              {meta?.counts.probe_runs ? (
                <div className="font-mono text-[10px] text-lab-muted">
                  +{meta.counts.probe_runs} probe runs (&lt;{meta.comparison_threshold ?? 30} tasks)
                </div>
              ) : null}
            </div>
          </div>
        </div>

        <div ref={stackRef} className="lg:col-span-5 will-change-transform">
          <div className="relative mx-auto max-w-md space-y-3">
            {heroTasks.length > 0 ? (
              heroTasks.slice(0, 3).map((t, idx) => (
                <div
                  key={t.task_id}
                  style={{
                    transform:
                      idx === 0
                        ? "translate3d(0, 0, 0)"
                        : idx === 1
                          ? "translate3d(14px, -4px, 0)"
                          : "translate3d(-10px, -6px, 0)",
                  }}
                  className="rounded-xl border border-lab-border bg-lab-card/95 p-2.5 shadow-2xl transition-transform duration-300 hover:-translate-y-1"
                >
                  <div className="flex items-center justify-between pb-2 px-1">
                    <span className="font-mono text-[11px] text-lab-blueBright">{t.task_id}</span>
                    <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] text-emerald-300 border border-emerald-500/30">
                      {t.verification_tier}
                    </span>
                  </div>
                  <img
                    src={t.image_url}
                    alt={`${t.chart_type.replace("_", " ")} chart: ${t.title}`}
                    width={500}
                    height={320}
                    className="w-full h-auto rounded-lg bg-white"
                    loading={idx === 0 ? "eager" : "lazy"}
                  />
                </div>
              ))
            ) : (
              <div className="rounded-xl border border-lab-border bg-lab-card p-8 text-center text-sm text-lab-muted">
                Loading verified sample charts from API…
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
};
