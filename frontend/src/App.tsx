import React, { Suspense, lazy, useEffect, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
import { apiClient } from "./api/client";
import { HeaderNav } from "./components/HeaderNav";
import { HeroSection } from "./components/HeroSection";
import { WhyItMatters } from "./components/WhyItMatters";
import { usePrefersReducedMotion } from "./hooks/usePrefersReducedMotion";
import type {
  FailureItem,
  GroupedFailureItem,
  MetaResponse,
  SummaryResponse,
  TaskDetailResponse,
  TaskSummary,
} from "./types/api";

const PipelineSection = lazy(() =>
  import("./components/PipelineSection").then((m) => ({ default: m.PipelineSection }))
);
const TaskExplorer = lazy(() =>
  import("./components/TaskExplorer").then((m) => ({ default: m.TaskExplorer }))
);
const LiveLab = lazy(() => import("./components/LiveLab").then((m) => ({ default: m.LiveLab })));
const ResultsDashboard = lazy(() =>
  import("./components/ResultsDashboard").then((m) => ({ default: m.ResultsDashboard }))
);
const MethodologyAndDataset = lazy(() =>
  import("./components/MethodologyAndDataset").then((m) => ({ default: m.MethodologyAndDataset }))
);

gsap.registerPlugin(ScrollTrigger);

export const App: React.FC = () => {
  const reducedMotion = usePrefersReducedMotion();
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [heroTasks, setHeroTasks] = useState<TaskSummary[]>([]);
  const [sampleDetail, setSampleDetail] = useState<TaskDetailResponse | null>(null);
  const [summary, setSummary] = useState<SummaryResponse | null>(null);
  const [failures, setFailures] = useState<FailureItem[]>([]);
  const [groupedFailures, setGroupedFailures] = useState<GroupedFailureItem[]>([]);
  const [groupedTotal, setGroupedTotal] = useState(0);
  const [resultsLoading, setResultsLoading] = useState(true);
  const [resultsError, setResultsError] = useState<string | null>(null);

  // Smooth scroll via Lenis wired cleanly to GSAP ticker
  useEffect(() => {
    if (reducedMotion) return;
    const lenis = new Lenis({ duration: 1.05, smoothWheel: true });
    lenis.on("scroll", ScrollTrigger.update);
    const tick = (time: number) => lenis.raf(time * 1000);
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);
    return () => {
      gsap.ticker.remove(tick);
      lenis.destroy();
    };
  }, [reducedMotion]);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .getMeta()
      .then((res) => {
        if (!cancelled) setMeta(res);
      })
      .catch(() => {
        // Handled cleanly in empty states
      });

    apiClient
      .listTasks({ limit: 3 })
      .then((res) => {
        if (cancelled) return;
        setHeroTasks(res.items);
        if (res.items[0]) {
          apiClient
            .getTaskDetail(res.items[0].task_id)
            .then((d) => {
              if (!cancelled) setSampleDetail(d);
            })
            .catch(() => {});
        }
      })
      .catch(() => {});

    setResultsLoading(true);
    Promise.all([apiClient.getSummary(), apiClient.getFailures(undefined, 9, undefined, undefined, 0)])
      .then(([sumRes, failRes]) => {
        if (cancelled) return;
        setSummary(sumRes);
        setFailures(failRes.items);
        setGroupedFailures(failRes.grouped_items ?? []);
        setGroupedTotal(failRes.grouped_total ?? failRes.total);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setResultsError(err instanceof Error ? err.message : "Failed to load results.");
        }
      })
      .finally(() => {
        if (!cancelled) setResultsLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="min-h-screen overflow-x-hidden bg-lab-bg text-lab-ink">
      <HeaderNav />
      <main id="main-content">
        <HeroSection meta={meta} heroTasks={heroTasks} />
        <WhyItMatters />
        <Suspense
          fallback={<div className="py-16 text-center text-sm text-lab-muted">Loading lab…</div>}
        >
          <PipelineSection sampleTask={sampleDetail} />
          <TaskExplorer meta={meta} />
          <LiveLab meta={meta} />
          <ResultsDashboard
            meta={meta}
            summary={summary}
            failures={failures}
            initialGroupedFailures={groupedFailures}
            initialGroupedTotal={groupedTotal}
            loading={resultsLoading}
            error={resultsError}
          />
          <MethodologyAndDataset summary={summary} />
        </Suspense>
      </main>
    </div>
  );
};

export default App;
