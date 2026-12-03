"""Composable visual challenge definitions and applicability rules."""

from __future__ import annotations

import io
import random

from PIL import Image

from pixelproof.constants import (
    DISTINCT_PALETTE,
    JPEG_NOISE_QUALITY,
    LOW_RES_SCALE,
    SIMILAR_PALETTE,
    ChallengeType,
    ChartType,
)
from pixelproof.models import RenderOptions

# Compatibility matrix: which challenges are visually meaningful and pixel-verifiable per chart type
CHART_CHALLENGE_COMPATIBILITY: dict[ChartType, tuple[ChallengeType, ...]] = {
    ChartType.BAR: (
        ChallengeType.NO_DATA_LABELS,
        ChallengeType.TRUNCATED_Y_AXIS,
        ChallengeType.LOG_SCALE,
        ChallengeType.DENSE_CATEGORIES,
        ChallengeType.ROTATED_LABELS,
        ChallengeType.GRIDLINE_CLUTTER,
        ChallengeType.LOW_RES_OR_JPEG_NOISE,
        ChallengeType.MISLEADING_TITLE,
        ChallengeType.REFERENCE_LINE_THRESHOLD,
    ),
    ChartType.GROUPED_BAR: (
        ChallengeType.NO_DATA_LABELS,
        ChallengeType.TRUNCATED_Y_AXIS,
        ChallengeType.DENSE_CATEGORIES,
        ChallengeType.SIMILAR_COLORS,
        ChallengeType.LEGEND_FAR_FROM_DATA,
        ChallengeType.ROTATED_LABELS,
        ChallengeType.GRIDLINE_CLUTTER,
        ChallengeType.LOW_RES_OR_JPEG_NOISE,
        ChallengeType.MISLEADING_TITLE,
        ChallengeType.REFERENCE_LINE_THRESHOLD,
    ),
    ChartType.STACKED_BAR: (
        ChallengeType.NO_DATA_LABELS,
        ChallengeType.DENSE_CATEGORIES,
        ChallengeType.SIMILAR_COLORS,
        ChallengeType.LEGEND_FAR_FROM_DATA,
        ChallengeType.ROTATED_LABELS,
        ChallengeType.GRIDLINE_CLUTTER,
        ChallengeType.LOW_RES_OR_JPEG_NOISE,
        ChallengeType.MISLEADING_TITLE,
        ChallengeType.REFERENCE_LINE_THRESHOLD,
    ),
    ChartType.LINE: (
        ChallengeType.NO_DATA_LABELS,
        ChallengeType.TRUNCATED_Y_AXIS,
        ChallengeType.DUAL_AXIS,
        ChallengeType.LOG_SCALE,
        ChallengeType.DENSE_CATEGORIES,
        ChallengeType.SIMILAR_COLORS,
        ChallengeType.LEGEND_FAR_FROM_DATA,
        ChallengeType.ROTATED_LABELS,
        ChallengeType.GRIDLINE_CLUTTER,
        ChallengeType.OVERLAPPING_SERIES,
        ChallengeType.LOW_RES_OR_JPEG_NOISE,
        ChallengeType.MISLEADING_TITLE,
        ChallengeType.REFERENCE_LINE_THRESHOLD,
    ),
    ChartType.PIE_DONUT: (
        ChallengeType.NO_DATA_LABELS,
        ChallengeType.SIMILAR_COLORS,
        ChallengeType.LEGEND_FAR_FROM_DATA,
        ChallengeType.LOW_RES_OR_JPEG_NOISE,
        ChallengeType.MISLEADING_TITLE,
    ),
    ChartType.SCATTER: (
        ChallengeType.NO_DATA_LABELS,
        ChallengeType.TRUNCATED_Y_AXIS,
        ChallengeType.SIMILAR_COLORS,
        ChallengeType.LEGEND_FAR_FROM_DATA,
        ChallengeType.GRIDLINE_CLUTTER,
        ChallengeType.OVERLAPPING_SERIES,
        ChallengeType.LOW_RES_OR_JPEG_NOISE,
        ChallengeType.MISLEADING_TITLE,
        ChallengeType.REFERENCE_LINE_THRESHOLD,
    ),
}


def select_challenges(
    rng: random.Random,
    chart_type: ChartType,
    target_count: int,
) -> list[ChallengeType]:
    """Select a compatible, non-conflicting list of challenges for a chart."""
    if target_count <= 0:
        return []

    candidates = list(CHART_CHALLENGE_COMPATIBILITY[chart_type])
    rng.shuffle(candidates)
    chosen: list[ChallengeType] = []

    for ch in candidates:
        if len(chosen) >= target_count:
            break
        # Avoid combining log_scale with truncated_y_axis or dual_axis to keep axes unambiguous
        if ch == ChallengeType.LOG_SCALE and (
            ChallengeType.TRUNCATED_Y_AXIS in chosen or ChallengeType.DUAL_AXIS in chosen
        ):
            continue
        if ch in (ChallengeType.TRUNCATED_Y_AXIS, ChallengeType.DUAL_AXIS) and (
            ChallengeType.LOG_SCALE in chosen
        ):
            continue
        # Dual axis already separates two scales; skip reference_line_threshold to avoid dual-axis ambiguity
        if ch == ChallengeType.DUAL_AXIS and ChallengeType.REFERENCE_LINE_THRESHOLD in chosen:
            continue
        if ch == ChallengeType.REFERENCE_LINE_THRESHOLD and ChallengeType.DUAL_AXIS in chosen:
            continue
        chosen.append(ch)

    return chosen


def get_palette(challenges: list[ChallengeType]) -> tuple[str, ...]:
    """Choose palette according to similar_colors challenge."""
    if ChallengeType.SIMILAR_COLORS in challenges:
        return SIMILAR_PALETTE
    return DISTINCT_PALETTE


def apply_challenge_render_options(
    base_options: RenderOptions,
    challenges: list[ChallengeType],
) -> RenderOptions:
    """Return a modified RenderOptions reflecting active challenges."""
    opts = base_options.model_copy(deep=True)
    if ChallengeType.NO_DATA_LABELS in challenges:
        opts.show_data_labels = False
    if ChallengeType.LOG_SCALE in challenges:
        opts.log_scale = True
    if ChallengeType.LEGEND_FAR_FROM_DATA in challenges:
        opts.legend_position = "bottom_outside"
    if ChallengeType.ROTATED_LABELS in challenges:
        opts.x_label_rotation = 45
    if ChallengeType.GRIDLINE_CLUTTER in challenges:
        opts.dense_gridlines = True
    if ChallengeType.LOW_RES_OR_JPEG_NOISE in challenges:
        opts.jpeg_noise = True
    return opts


def apply_post_render_degradation(img: Image.Image) -> Image.Image:
    """Apply deterministic downscale/upscale and JPEG compression artifacts."""
    w, h = img.size
    small_w = max(120, int(round(w * LOW_RES_SCALE)))
    small_h = max(80, int(round(h * LOW_RES_SCALE)))
    downscaled = img.resize((small_w, small_h), Image.Resampling.BILINEAR)
    upscaled = downscaled.resize((w, h), Image.Resampling.BILINEAR)

    buf = io.BytesIO()
    upscaled.convert("RGB").save(buf, format="JPEG", quality=JPEG_NOISE_QUALITY)
    buf.seek(0)
    return Image.open(buf).convert("RGB")
