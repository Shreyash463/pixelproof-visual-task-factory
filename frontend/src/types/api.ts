export interface ModelCoverageItem {
  model: string;
  role: string;
  coverage: number;
  target_coverage: number;
  status: string;
}

export interface MetaResponse {
  dataset_version: string;
  generated_at: string | null;
  chart_types: string[];
  question_types: string[];
  challenges: string[];
  difficulties: string[];
  models: ModelCoverageItem[];
  counts: {
    tasks: number;
    standard_tasks?: number;
    hard_tasks?: number;
    verified_tasks: number;
    verified_checks_total: number;
    models_evaluated: number;
  };
  evaluation_status: string;
  live_eval_remaining: number;
}

export interface TaskSummary {
  task_id: string;
  split?: string;
  chart_type: string;
  question_type: string;
  answer_type: string;
  difficulty: string;
  visual_challenges: string[];
  question: string;
  title: string;
  domain: string;
  units: string;
  image_url: string;
  verification_tier: string;
  max_pixel_error_ratio: number | null;
  all_deterministic_passed: boolean;
}

export interface TaskListResponse {
  total: number;
  limit: number;
  offset: number;
  items: TaskSummary[];
}

export interface ChoiceOption {
  label: string;
  text: string;
}

export interface VerificationCheckResult {
  passed: boolean;
  detail: string;
  metrics: Record<string, unknown>;
}

export interface VerificationRecord {
  verification_tier: string;
  render_fidelity: VerificationCheckResult;
  answer_recomputed: VerificationCheckResult;
  differential_check: VerificationCheckResult;
  uniqueness_and_margin: VerificationCheckResult;
  name_color_consistency?: VerificationCheckResult | null;
  text_only_control: VerificationCheckResult | null;
  all_deterministic_passed: boolean;
  max_pixel_error_ratio: number | null;
}

export interface SeriesData {
  name: string;
  values: number[];
  color: string;
  secondary_axis: boolean;
  x_values: number[] | null;
}

export interface ChartSpec {
  seed: number;
  spec_hash: string;
  chart_type: string;
  theme_id: string;
  domain: string;
  title: string;
  display_title: string;
  x_label: string;
  y_label: string;
  secondary_y_label: string | null;
  units: string;
  categories: string[];
  series: SeriesData[];
  active_challenges: string[];
  render_options: Record<string, unknown>;
}

export interface Task {
  task_id: string;
  split?: string;
  seed: number;
  spec_hash: string;
  chart_type: string;
  question_type: string;
  answer_type: string;
  difficulty: string;
  visual_challenges: string[];
  question: string;
  choices: ChoiceOption[];
  reference_answer: string | number | boolean;
  tolerance: number | null;
  rationale: string;
  alt_text: string;
  image_filename: string;
  spec: ChartSpec;
  verification: VerificationRecord;
}

export interface ModelPredictionRecord {
  task_id: string;
  model: string;
  mode: string;
  prompt_version: string;
  raw_text: string;
  parsed_answer: string | number | boolean | null;
  parse_failed: boolean;
  is_correct: boolean;
  latency_ms: number;
  error: string | null;
  timestamp_utc: string;
}

export interface TaskDetailResponse {
  task: Task;
  image_url: string;
  model_results: ModelPredictionRecord[];
}

export interface AccuracyWithCI {
  correct: number;
  total: number;
  accuracy: number;
  ci_low: number;
  ci_high: number;
  parse_failures: number;
}

export interface ChallengePenaltyRow {
  challenge: string;
  with_count?: number;
  without_count?: number;
  with_challenge: AccuracyWithCI;
  without_challenge: AccuracyWithCI;
  penalty_percentage_points: number;
  diff_ci_low_pp?: number;
  diff_ci_high_pp?: number;
  is_significant?: boolean;
  significance_label?: string;
}

export interface SplitBreakdown {
  overall: AccuracyWithCI;
  image_required_core: AccuracyWithCI;
  by_chart_type: Record<string, AccuracyWithCI>;
  by_question_type: Record<string, AccuracyWithCI>;
  by_difficulty: Record<string, AccuracyWithCI>;
  challenge_penalties: ChallengePenaltyRow[];
}

export interface DisagreementPrediction {
  model?: string;
  parsed_answer: string | number | boolean | null;
  is_correct: boolean;
  parse_failed: boolean;
  latency_ms: number;
}

export interface DisagreementItem {
  task_id: string;
  split: string;
  chart_type: string;
  question_type: string;
  difficulty: string;
  challenges: string[];
  question: string;
  reference_answer: string | number | boolean;
  image_url: string;
  predictions: Record<string, DisagreementPrediction> | DisagreementPrediction[];
}

export interface FailureExample {
  task_id: string;
  chart_type: string;
  question_type: string;
  difficulty: string;
  challenges: string[];
  question: string;
  model: string;
  model_answer: string | number | boolean | null;
  reference_answer: string | number | boolean;
  parse_failed: boolean;
}

export interface FailureModeGroup {
  failure_mode: string;
  failure_count: number;
  examples: FailureExample[];
}

export interface ModelSummary {
  model: string;
  role: string;
  coverage: number;
  target_coverage: number;
  total_dataset_tasks: number;
  status: string;
  overall: AccuracyWithCI;
  image_required_core: AccuracyWithCI;
  by_chart_type: Record<string, AccuracyWithCI>;
  by_question_type: Record<string, AccuracyWithCI>;
  by_difficulty: Record<string, AccuracyWithCI>;
  by_split?: Record<string, AccuracyWithCI>;
  by_split_image_core?: Record<string, AccuracyWithCI>;
  split_breakdowns?: Record<string, SplitBreakdown>;
  challenge_penalties: ChallengePenaltyRow[];
  top_failure_modes: FailureModeGroup[];
  avg_latency_ms: number;
}

export interface SummaryResponse {
  dataset_version?: string;
  prompt_version?: string;
  generated_at_utc?: string;
  evaluation_status: string;
  dataset: {
    total_tasks: number;
    tasks_with_challenges?: number;
    challenge_ratio?: number;
    by_split?: Record<string, number>;
    by_chart_type?: Record<string, number>;
    by_question_type?: Record<string, number>;
    by_difficulty?: Record<string, number>;
    by_challenge?: Record<string, number>;
  };
  validation?: {
    total_attempted: number;
    total_accepted: number;
    total_dropped: number;
    drop_rate: number;
    pass_rates_by_check: Record<string, number>;
    pass_rates_by_chart_type: Record<string, Record<string, number>>;
    mean_pixel_error_ratio: number;
    max_pixel_error_ratio: number;
    pixel_verified_count: number;
    construction_verified_count: number;
  };
  text_only_control?: {
    covered: number;
    total_tasks: number;
    accuracy_ci: AccuracyWithCI;
    chance_baseline: {
      overall_chance: number;
      mc_count: number;
      boolean_count: number;
      open_count: number;
    };
    image_required_core_count: number;
    solved_without_image_count: number;
    by_split?: Record<
      string,
      {
        covered: number;
        total_tasks: number;
        accuracy_ci: AccuracyWithCI;
        image_required_core_count: number;
        solved_without_image_count: number;
      }
    >;
  };
  models: Record<string, ModelSummary>;
  disagreements?: DisagreementItem[];
  combined_failure_modes?: FailureModeGroup[];
}

export interface FailureItem {
  task_id: string;
  split?: string;
  model: string;
  chart_type: string;
  question_type: string;
  difficulty: string;
  challenges: string[];
  question: string;
  model_answer: string | number | boolean | null;
  reference_answer: string | number | boolean;
  parse_failed: boolean;
  rationale: string;
  image_url: string;
}

export interface FailuresResponse {
  total: number;
  items: FailureItem[];
}

export interface GenerateTaskRequest {
  seed?: number;
  chart_type?: string;
  question_type?: string;
  difficulty?: string;
}

export interface GenerateTaskResponse {
  task: Task;
  image_url: string;
}

export interface EvaluateOneResponse {
  task_id: string;
  model: string;
  source: "live" | "cached";
  raw_text: string;
  parsed_answer: string | number | boolean | null;
  reference_answer: string | number | boolean;
  is_correct: boolean;
  parse_failed: boolean;
  latency_ms: number;
  remaining_daily_quota: number;
  note?: string | null;
}
