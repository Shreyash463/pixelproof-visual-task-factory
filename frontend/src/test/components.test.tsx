import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ResultsDashboard } from "../components/ResultsDashboard";
import { TaskExplorer } from "../components/TaskExplorer";
import type { MetaResponse, SummaryResponse } from "../types/api";

const MOCK_META: MetaResponse = {
  dataset_version: "2.0.0",
  generated_at: "2026-12-03T00:00:00Z",
  chart_types: ["bar", "line"],
  question_types: ["value_lookup", "comparison"],
  challenges: ["truncated_y_axis"],
  difficulties: ["easy", "hard"],
  models: [],
  counts: {
    tasks: 10,
    standard_tasks: 6,
    hard_tasks: 4,
    verified_tasks: 10,
    verified_checks_total: 50,
    models_evaluated: 0,
  },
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

    const hardBtn = screen.getByRole("button", { name: /Hard \(4\)/i });
    fireEvent.click(hardBtn);
    await waitFor(() =>
      expect(mockFetch.mock.calls.some((c) => String(c[0]).includes("split=hard"))).toBe(true)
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

  it("renders model comparison, Newcombe penalty significance, and disagreements", () => {
    const popSummary: SummaryResponse = {
      evaluation_status: "complete",
      prompt_version: "v1.0",
      dataset: { total_tasks: 312, by_split: { standard: 216, hard: 96 } },
      validation: {
        total_attempted: 312,
        total_accepted: 312,
        total_dropped: 0,
        drop_rate: 0,
        pass_rates_by_check: {
          render_fidelity: 1,
          name_color_consistency: 1,
        },
        pass_rates_by_chart_type: {},
        mean_pixel_error_ratio: 0.004,
        max_pixel_error_ratio: 0.012,
        pixel_verified_count: 312,
        construction_verified_count: 0,
      },
      models: {
        "gemini-3.5-flash-lite": {
          model: "gemini-3.5-flash-lite",
          role: "primary",
          coverage: 216,
          target_coverage: 312,
          total_dataset_tasks: 312,
          status: "partial",
          overall: { correct: 162, total: 216, accuracy: 0.75, ci_low: 0.69, ci_high: 0.80, parse_failures: 0 },
          image_required_core: { correct: 140, total: 190, accuracy: 0.737, ci_low: 0.67, ci_high: 0.79, parse_failures: 0 },
          by_chart_type: {},
          by_question_type: {},
          by_difficulty: {},
          challenge_penalties: [
            {
              challenge: "truncated_y_axis",
              with_count: 10,
              without_count: 206,
              with_challenge: { correct: 7, total: 10, accuracy: 0.7, ci_low: 0.4, ci_high: 0.89, parse_failures: 0 },
              without_challenge: { correct: 155, total: 206, accuracy: 0.752, ci_low: 0.69, ci_high: 0.81, parse_failures: 0 },
              penalty_percentage_points: 5.2,
              diff_ci_low_pp: -18.0,
              diff_ci_high_pp: 31.0,
              is_significant: false,
              significance_label: "not significant (95% CI includes 0)",
            },
          ],
          top_failure_modes: [],
          avg_latency_ms: 420,
        },
      },
      disagreements: [
        {
          task_id: "pp_deadbeef",
          split: "hard",
          chart_type: "bar",
          question_type: "difference",
          difficulty: "hard",
          challenges: ["no_data_labels", "truncated_y_axis"],
          question: "What is the gap?",
          reference_answer: 40,
          image_url: "/api/tasks/pp_deadbeef/image",
          predictions: {
            "gemini-3.5-flash-lite": { parsed_answer: 20, is_correct: false, parse_failed: false, latency_ms: 400 },
            "gemini-3.1-flash-lite": { parsed_answer: 40, is_correct: true, parse_failed: false, latency_ms: 500 },
          },
        },
      ],
    };
    render(<ResultsDashboard summary={popSummary} failures={[]} loading={false} error={null} />);
    expect(screen.getAllByText(/gemini-3.5-flash-lite/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Name-Color Consistency/i)).toBeInTheDocument();
    expect(screen.getByText(/not significant/i)).toBeInTheDocument();
    expect(screen.getByText(/Where Models Disagree/i)).toBeInTheDocument();
  });
});
