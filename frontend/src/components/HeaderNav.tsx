import React, { useEffect, useRef, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { usePrefersReducedMotion } from "../hooks/usePrefersReducedMotion";

const NAV_LINKS: ReadonlyArray<{ href: string; id: string; label: string }> = [
  { href: "#why", id: "why", label: "Why It Matters" },
  { href: "#pipeline", id: "pipeline", label: "Pipeline" },
  { href: "#explorer", id: "explorer", label: "Explorer" },
  { href: "#lab", id: "lab", label: "Live Lab" },
  { href: "#results", id: "results", label: "Results" },
  { href: "#methodology", id: "methodology", label: "Methodology" },
];

export const HeaderNav: React.FC = () => {
  const reducedMotion = usePrefersReducedMotion();
  const progressRef = useRef<HTMLDivElement | null>(null);
  const [activeId, setActiveId] = useState<string>("");

  useEffect(() => {
    let raf = 0;
    let lastActive = "";

    const update = () => {
      raf = 0;
      if (progressRef.current) {
        const doc = document.documentElement;
        const max = Math.max(1, doc.scrollHeight - window.innerHeight);
        const ratio = Math.min(1, Math.max(0, window.scrollY / max));
        progressRef.current.style.transform = `scaleX(${ratio.toFixed(4)})`;
      }

      // Compute active section dynamically so lazy-loaded Suspense sections are always tracked
      let nextActive = "";
      if (window.scrollY > 120) {
        const triggerOffset = 160;
        for (const item of NAV_LINKS) {
          const el = document.getElementById(item.id);
          if (el && el.getBoundingClientRect().top <= triggerOffset) {
            nextActive = item.id;
          }
        }
      }
      if (nextActive !== lastActive) {
        lastActive = nextActive;
        setActiveId(nextActive);
        if (nextActive && window.location.hash !== `#${nextActive}`) {
          window.history.replaceState(null, "", `#${nextActive}`);
        }
      }
    };

    const onScroll = () => {
      if (!raf) raf = window.requestAnimationFrame(update);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    update();

    return () => {
      window.removeEventListener("scroll", onScroll);
      if (raf) window.cancelAnimationFrame(raf);
    };
  }, [reducedMotion]);

  return (
    <header className="sticky top-0 z-40 border-b border-lab-border/80 bg-lab-bg/95">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-lab-blue focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        Skip to content
      </a>
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
        <a
          href="#top"
          className="inline-flex items-center gap-2.5 text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright rounded-lg px-1"
        >
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-lab-blue to-lab-orange text-white shadow">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="font-display text-lg font-bold tracking-tight">PixelProof</span>
        </a>

        <nav aria-label="Primary navigation" className="hidden lg:flex items-center gap-6">
          {NAV_LINKS.map((item) => {
            const isActive = activeId === item.id;
            return (
              <a
                key={item.href}
                href={item.href}
                aria-current={isActive ? "location" : undefined}
                className={`whitespace-nowrap text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright rounded px-2 py-1 ${
                  isActive
                    ? "bg-lab-blue/15 text-lab-blueBright"
                    : "text-lab-muted hover:text-white"
                }`}
              >
                {item.label}
              </a>
            );
          })}
        </nav>

        <a
          href="#lab"
          className="rounded-lg border border-lab-blue/40 bg-lab-blue/15 px-3.5 py-1.5 text-xs font-semibold text-lab-blueBright hover:bg-lab-blue/25 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-lab-blueBright"
        >
          Open Live Lab
        </a>
      </div>
      <div className="h-0.5 w-full bg-lab-border/50 overflow-hidden" aria-hidden="true">
        <div
          ref={progressRef}
          className="h-full w-full origin-left bg-gradient-to-r from-lab-blue via-lab-blueBright to-lab-orange"
          style={{ transform: "scaleX(0)" }}
        />
      </div>
    </header>
  );
};
