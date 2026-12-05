"""Pydantic v2 data models for PixelProof charts, tasks, verification, and APIs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from pixelproof.constants import (
    AnswerType,
    ChallengeType,
    ChartType,
    Difficulty,
    QuestionType,
)


class SeriesData(BaseModel):
    """A single plotted data series."""

    name: str
    values: list[float]
    color: str
    secondary_axis: bool = False
    x_values: list[float] | None = None


class RenderOptions(BaseModel):
    """Composable rendering configuration derived from active challenges."""

    show_data_labels: bool = True
    y_min: float = 0.0
    y_max: float = 100.0
    y_minor_step: float = 5.0
    y_major_step: float = 20.0
    secondary_y_min: float | None = None
    secondary_y_max: float | None = None
    secondary_y_minor_step: float | None = None
    log_scale: bool = False
    legend_position: str = "upper_right"
    x_label_rotation: int = 0
    dense_gridlines: bool = False
    jpeg_noise: bool = False
    is_donut: bool = False
    reference_threshold: float | None = None
    reference_label: str | None = None
    misleading_callout: str | None = None
    figure_width_px: int = 1000
    figure_height_px: int = 640
    dpi: int = 100


class ChartSpec(BaseModel):
    """Single source of truth for synthetic chart generation and answer derivation."""

    seed: int
    spec_hash: str = ""
    chart_type: ChartType
    theme_id: str
    domain: str
    title: str
    display_title: str
    x_label: str
    y_label: str
    secondary_y_label: str | None = None
    units: str
    categories: list[str]
    series: list[SeriesData]
    active_challenges: list[ChallengeType] = Field(default_factory=list)
    render_options: RenderOptions
    anti_leak_v2: bool = False


class VerificationCheckResult(BaseModel):
    """Outcome of a single independent verification check."""

    passed: bool
    detail: str
    metrics: dict[str, Any] = Field(default_factory=dict)


class VerificationRecord(BaseModel):
    """Complete independent verification record stored per task."""

    verification_tier: str  # "pixel-verified" or "construction-verified"
    render_fidelity: VerificationCheckResult
    answer_recomputed: VerificationCheckResult
    differential_check: VerificationCheckResult
    uniqueness_and_margin: VerificationCheckResult
    name_color_consistency: VerificationCheckResult | None = None
    text_only_control: VerificationCheckResult | None = None
    all_deterministic_passed: bool = False
    max_pixel_error_ratio: float | None = None


class ChoiceOption(BaseModel):
    """Multiple-choice option."""

    label: str  # "A", "B", "C", "D"
    text: str


class Task(BaseModel):
    """A complete verified visual reasoning task."""

    task_id: str
    seed: int
    spec_hash: str
    split: str = "standard"
    chart_type: ChartType
    question_type: QuestionType
    answer_type: AnswerType
    difficulty: Difficulty
    visual_challenges: list[ChallengeType]
    question: str
    choices: list[ChoiceOption] = Field(default_factory=list)
    reference_answer: str | float | bool
    tolerance: float | None = None
    rationale: str
    alt_text: str
    image_filename: str
    spec: ChartSpec
    verification: VerificationRecord


class TaskSummary(BaseModel):
    """Lightweight task representation for listing and filtering."""

    task_id: str
    split: str = "standard"
    chart_type: ChartType
    question_type: QuestionType
    answer_type: AnswerType
    difficulty: Difficulty
    visual_challenges: list[ChallengeType]
    question: str
    title: str
    domain: str
    units: str
    image_url: str
    verification_tier: str
    max_pixel_error_ratio: float | None = None
    all_deterministic_passed: bool


class ModelPredictionRecord(BaseModel):
    """Append-only JSONL record for a single model evaluation call."""

    task_id: str
    model: str
    mode: str  # "image" or "text_only"
    prompt_version: str
    raw_text: str
    parsed_answer: str | float | bool | None = None
    parse_failed: bool = False
    is_correct: bool = False
    latency_ms: float = 0.0
    error: str | None = None
    stale: bool = False
    timestamp_utc: str


class ValidationReport(BaseModel):
    """Aggregate verification pass rates and pixel error statistics."""

    dataset_version: str
    total_attempted: int
    total_accepted: int
    total_dropped: int
    drop_rate: float
    pass_rates_by_check: dict[str, float]
    pass_rates_by_chart_type: dict[str, dict[str, float]]
    mean_pixel_error_ratio: float
    max_pixel_error_ratio: float
    pixel_verified_count: int
    construction_verified_count: int


class AccuracyWithCI(BaseModel):
    """Accuracy metric with Wilson 95% confidence interval."""

    correct: int
    total: int
    accuracy: float
    ci_low: float
    ci_high: float
    parse_failures: int = 0


class GenerateTaskRequest(BaseModel):
    """Request payload for POST /api/generate."""

    seed: int | None = Field(default=None, ge=1, le=2_147_483_647)
    chart_type: ChartType | None = None
    question_type: QuestionType | None = None
    difficulty: Difficulty | None = None


class EvaluateOneRequest(BaseModel):
    """Request payload for POST /api/evaluate-one."""

    task_id: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    model: str | None = Field(default=None, max_length=128)


class EvaluateOneResponse(BaseModel):
    """Response payload for POST /api/evaluate-one."""

    task_id: str
    model: str
    requested_model: str | None = None
    answered_by_model: str | None = None
    fallback_used: bool = False
    source: str  # "live" or "cached"
    raw_text: str
    parsed_answer: str | float | bool | None
    reference_answer: str | float | bool
    is_correct: bool
    parse_failed: bool
    latency_ms: float
    remaining_daily_quota: int
    note: str | None = None
