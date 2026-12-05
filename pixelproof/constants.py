"""Central constants and configuration defaults for PixelProof."""

from __future__ import annotations

from enum import StrEnum


class ChartType(StrEnum):
    """Supported synthetic chart types."""

    BAR = "bar"
    GROUPED_BAR = "grouped_bar"
    STACKED_BAR = "stacked_bar"
    LINE = "line"
    PIE_DONUT = "pie_donut"
    SCATTER = "scatter"


class ChallengeType(StrEnum):
    """Visual challenges applied to chart specifications and renders."""

    NO_DATA_LABELS = "no_data_labels"
    TRUNCATED_Y_AXIS = "truncated_y_axis"
    DUAL_AXIS = "dual_axis"
    LOG_SCALE = "log_scale"
    DENSE_CATEGORIES = "dense_categories"
    SIMILAR_COLORS = "similar_colors"
    LEGEND_FAR_FROM_DATA = "legend_far_from_data"
    ROTATED_LABELS = "rotated_labels"
    GRIDLINE_CLUTTER = "gridline_clutter"
    OVERLAPPING_SERIES = "overlapping_series"
    LOW_RES_OR_JPEG_NOISE = "low_res_or_jpeg_noise"
    MISLEADING_TITLE = "misleading_title"
    REFERENCE_LINE_THRESHOLD = "reference_line_threshold"


class QuestionType(StrEnum):
    """Deterministic question types."""

    VALUE_LOOKUP = "value_lookup"
    COMPARISON = "comparison"
    ARGMAX_ARGMIN = "argmax_argmin"
    RANK_K = "rank_k"
    DIFFERENCE = "difference"
    RATIO_OR_PERCENT_CHANGE = "ratio_or_percent_change"
    SUM_OR_TOTAL = "sum_or_total"
    TREND_DIRECTION = "trend_direction"
    LARGEST_CHANGE_BETWEEN_PERIODS = "largest_change_between_periods"
    COUNT_ABOVE_THRESHOLD = "count_above_threshold"
    SHARE_OF_TOTAL = "share_of_total"


class AnswerType(StrEnum):
    """Supported answer schemas."""

    NUMERIC = "numeric"
    MULTIPLE_CHOICE = "multiple_choice"
    CATEGORICAL = "categorical"
    BOOLEAN = "boolean"


class Difficulty(StrEnum):
    """Task difficulty tiers."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


# Dataset generation defaults
DATASET_VERSION = "2.0.0"
DEFAULT_MASTER_SEED = 20260401
HARD_MASTER_SEED = 20269001
DEFAULT_TARGET_TASKS = 216
HARD_SPLIT_TARGET_TASKS = 96
MAX_REGEN_ATTEMPTS = 35
CHALLENGE_TARGET_RATIO = 0.55  # >= 45% required

# Rendering defaults (deterministic, ~1000x640)
FIGURE_WIDTH_PX = 1000
FIGURE_HEIGHT_PX = 640
FIGURE_DPI = 100
FIGURE_SIZE_INCHES = (FIGURE_WIDTH_PX / FIGURE_DPI, FIGURE_HEIGHT_PX / FIGURE_DPI)
FONT_FAMILY = "DejaVu Sans"
BACKGROUND_COLOR = "#FFFFFF"
PLOT_BG_COLOR = "#F4F6FA"
TEXT_COLOR = "#111827"
MUTED_TEXT_COLOR = "#4B5563"
AXIS_EDGE_COLOR = "#1F2937"
GRID_COLOR = "#D1D5DB"
REF_LINE_COLOR = "#DC2626"

# High-contrast distinguishable palette (RGB hex, carefully separated in RGB space for pixel reading)
DISTINCT_PALETTE: tuple[str, ...] = (
    "#1D4ED8",  # Royal Blue
    "#EA580C",  # Warm Orange
    "#059669",  # Emerald Green
    "#9333EA",  # Purple
    "#0891B2",  # Cyan
    "#DB2777",  # Pink
)

# Similar-colors challenge palette (still separable by exact RGB mask in PNG, visually close)
SIMILAR_PALETTE: tuple[str, ...] = (
    "#1E40AF",  # Deep Blue
    "#2563EB",  # Medium Blue
    "#3B82F6",  # Bright Blue
    "#0284C7",  # Sky Blue
    "#4338CA",  # Indigo Blue
    "#60A5FA",  # Light Blue
)

# Data recoverability & validation thresholds
MIN_GAP_SPAN_RATIO = 0.035  # > 3% of axis span
PIE_MIN_SHARE_PCT = 4.5  # > 4% minimum slice
PIE_MIN_DIFF_PCT = 3.2  # > 3 percentage points between compared slices
MAX_PIXEL_ERROR_RATIO = 0.015  # 1.5% of axis span
TOLERANCE_SPAN_RATIO = 0.01  # 1% of axis span
JPEG_NOISE_QUALITY = 38
LOW_RES_SCALE = 0.52

# Difficulty computation weights: score = reasoning_steps + len(active_challenges)
QUESTION_REASONING_STEPS: dict[QuestionType, int] = {
    QuestionType.VALUE_LOOKUP: 1,
    QuestionType.COMPARISON: 2,
    QuestionType.ARGMAX_ARGMIN: 2,
    QuestionType.TREND_DIRECTION: 2,
    QuestionType.SHARE_OF_TOTAL: 2,
    QuestionType.RANK_K: 3,
    QuestionType.DIFFERENCE: 3,
    QuestionType.COUNT_ABOVE_THRESHOLD: 3,
    QuestionType.SUM_OR_TOTAL: 4,
    QuestionType.RATIO_OR_PERCENT_CHANGE: 4,
    QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS: 4,
}
EASY_MAX_COMPLEXITY = 2
MEDIUM_MAX_COMPLEXITY = 4

# Evaluation & rate limiting
PROMPT_VERSION = "v1.0"
DEFAULT_RPM_LIMIT = 12
DEFAULT_SECONDARY_SUBSET_SIZE = 40
MIN_TASKS_FOR_COMPARISON = 30
DEFAULT_LIVE_EVAL_DAILY_CAP = 20
LIVE_EVAL_PER_IP_RPM = 3
WILSON_Z_95 = 1.959963984540054

# API & caching
MAX_EPHEMERAL_CACHE_SIZE = 64
MAX_DOWNLOAD_ZIP_BYTES = 80 * 1024 * 1024
MAX_REQUEST_BODY_BYTES = 64 * 1024
