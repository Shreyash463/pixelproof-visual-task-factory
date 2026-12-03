"""Margin checks ensuring answer-determining gaps exceed visual ambiguity thresholds."""

from __future__ import annotations

from pixelproof.constants import (
    MIN_GAP_SPAN_RATIO,
    PIE_MIN_DIFF_PCT,
    PIE_MIN_SHARE_PCT,
    ChartType,
    QuestionType,
)
from pixelproof.models import ChartSpec, VerificationCheckResult
from pixelproof.questions.answers import derive_query_plan


def check_margins(spec: ChartSpec, question_type: QuestionType) -> VerificationCheckResult:
    """Verify minimum slice sizes, threshold clearance, and compared value margins."""
    opts = spec.render_options
    plan = derive_query_plan(spec, question_type)

    if spec.chart_type == ChartType.PIE_DONUT:
        vals = spec.series[0].values
        min_val = min(vals)
        if min_val < PIE_MIN_SHARE_PCT:
            return VerificationCheckResult(
                passed=False,
                detail=f"Pie slice {min_val}% is below minimum {PIE_MIN_SHARE_PCT}%.",
            )
        sorted_v = sorted(vals)
        min_diff = min(sorted_v[i + 1] - sorted_v[i] for i in range(len(sorted_v) - 1))
        if min_diff < PIE_MIN_DIFF_PCT:
            return VerificationCheckResult(
                passed=False,
                detail=f"Pie slice gap {min_diff:.1f}pp is below {PIE_MIN_DIFF_PCT}pp.",
            )
        return VerificationCheckResult(
            passed=True,
            detail=f"Pie slices >= {min_val:.1f}% with min pairwise gap {min_diff:.1f}pp.",
            metrics={"min_slice": min_val, "min_gap_pp": round(min_diff, 2)},
        )

    ser = spec.series[plan.series_idx]
    s_ymin = opts.secondary_y_min if (ser.secondary_axis and opts.secondary_y_min is not None) else opts.y_min
    s_ymax = opts.secondary_y_max if (ser.secondary_axis and opts.secondary_y_max is not None) else opts.y_max
    span = max(1e-6, s_ymax - s_ymin)

    if spec.chart_type == ChartType.STACKED_BAR and plan.stacked_total_mode:
        vals = [sum(s.values[i] for s in spec.series) for i in range(len(spec.categories))]
    else:
        vals = list(ser.values)

    if question_type in (QuestionType.COMPARISON, QuestionType.DIFFERENCE) and spec.chart_type != ChartType.SCATTER:
        gap = abs(vals[plan.cat_idx_a] - vals[plan.cat_idx_b]) / span
        if gap < MIN_GAP_SPAN_RATIO:
            return VerificationCheckResult(
                passed=False,
                detail=f"Compared gap {gap * 100:.2f}% is below {MIN_GAP_SPAN_RATIO * 100:.1f}% of span.",
            )

    if question_type == QuestionType.COUNT_ABOVE_THRESHOLD:
        min_t_gap = min(abs(v - plan.threshold) / span for v in vals)
        if min_t_gap < MIN_GAP_SPAN_RATIO * 0.8:
            return VerificationCheckResult(
                passed=False,
                detail=f"Value too close to threshold ({min_t_gap * 100:.2f}% of span).",
            )

    sorted_v = sorted(vals)
    min_adj_gap = min((sorted_v[i + 1] - sorted_v[i]) / span for i in range(len(sorted_v) - 1)) if len(sorted_v) > 1 else 1.0
    if question_type in (QuestionType.ARGMAX_ARGMIN, QuestionType.RANK_K) and min_adj_gap < MIN_GAP_SPAN_RATIO * 0.7:
        return VerificationCheckResult(
            passed=False,
            detail=f"Adjacent rank gap {min_adj_gap * 100:.2f}% too small for unambiguous ranking.",
        )

    return VerificationCheckResult(
        passed=True,
        detail=f"Margin checks passed (min adjacent gap {min_adj_gap * 100:.2f}% of span).",
        metrics={"min_adjacent_gap_ratio": round(min_adj_gap, 4)},
    )
