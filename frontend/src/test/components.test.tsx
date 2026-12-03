import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ResultsDashboard } from "../components/ResultsDashboard";
import { TaskExplorer } from "../components/TaskExplorer";
import type { MetaResponse, SummaryResponse } from "../types/api";

const MOCK_META: MetaResponse = {
  dataset_version: "1.0.0",
  generated_at: "2026-12-03T00:00:00Z",
  chart_types: ["bar", "line"],
  question_types: ["value_lookup", "comparison"],
  challenges: ["truncated_y_axis"],
  difficulties: ["easy", "hard"],
  models: [],
  counts: { tasks: 2, verified_tasks: 2, verified_checks_total: 8, models_evaluated: 0 },
  evaluation_status: "evaluation_pending_key",
  live_eval_remaining: 30,
};

describe("TaskExplorer", () => {
  it("renders tasks and sends filter updates", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        total: 1,
        limit: 9,
        offset: 0,
        items: [
          {
            task_id: "pp_12345678",
            chart_type: "bar",
            question_type: "value_lookup",
            answer_type: "numeric",
            difficulty: "easy",
            visual_challenges: [],
            question: "What is the plotted value for Mumbai Metro?",
            title: "Quarterly Revenue",
            domain: "Finance",
            units: "INR Cr",
            image_url: "/api/tasks/pp_12345678/image",
            verification_tier: "pixel-verified",
            max_pixel_error_ratio: 0.002,
            all_deterministic_passed: true,
          },
        ],
      }),
    });
    vi.stubGlobal("fetch", mockFetch);

    render(<TaskExplorer meta={MOCK_META} />);
    await waitFor(() =>
      expect(screen.getByText(/What is the plotted value for Mumbai Metro/i)).toBeInTheDocument()
    );

    const chartSelect = screen.getByLabelText("Chart Type");
    fireEvent.change(chartSelect, { target: { value: "line" } });
    await waitFor(() =>
      expect(mockFetch.mock.calls.some((c) => String(c[0]).includes("chart_type=line"))).toBe(true)
    );
    vi.unstubAllGlobals();
  });
});

describe("ResultsDashboard", () => {
  it("shows honest empty state when no model results exist", () => {
    const emptySummary: SummaryResponse = {
      evaluation_status: "evaluation_pending_key",
      dataset: { total_tasks: 216 },
      models: {},
    };
    render(<ResultsDashboard summary={emptySummary} failures={[]} loading={false} error={null} />);
    expect(screen.getByText(/No live model results recorded yet/i)).toBeInTheDocument();
  });

  it("renders model comparison rows when summary has models", () => {
    const popSummary: SummaryResponse = {
      evaluation_status: "complete",
      prompt_version: "v1.0",
      dataset: { total_tasks: 216 },
      models: {
        "gemini-3.5-flash-lite": {
          model: "gemini-3.5-flash-lite",
          role: "primary",
          coverage: 216,
          target_coverage: 216,
          total_dataset_tasks: 216,
          status: "complete",
          overall: { correct: 162, total: 216, accuracy: 0.75, ci_low: 0.69, ci_high: 0.80, parse_failures: 0 },
          image_required_core: { correct: 140, total: 190, accuracy: 0.737, ci_low: 0.67, ci_high: 0.79, parse_failures: 0 },
          by_chart_type: {},
          by_question_type: {},
          by_difficulty: {},
          challenge_penalties: [],
          top_failure_modes: [],
          avg_latency_ms: 420,
        },
      },
    };
    render(<ResultsDashboard summary={popSummary} failures={[]} loading={false} error={null} />);
    expect(screen.getAllByText(/gemini-3.5-flash-lite/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/216\/216/i).length).toBeGreaterThan(0);
  });
});
