"""Uniqueness checks (no ties on rank/argmax/argmin, exactly one valid MC option)."""

from __future__ import annotations

from pixelproof.constants import AnswerType, ChartType, QuestionType
from pixelproof.models import ChartSpec, VerificationCheckResult
from pixelproof.questions.answers import AnswerResult, compute_answer
from pixelproof.validation.margin import check_margins


def check_uniqueness_and_margin(
    spec: ChartSpec,
    question_type: QuestionType,
    answer_res: AnswerResult | None = None,
) -> VerificationCheckResult:
    """Verify no ties for rank/extrema, unique MC choices, and safe data margins."""
    res = answer_res or compute_answer(spec, question_type)
    plan = res.plan

    if spec.chart_type == ChartType.SCATTER:
        if question_type == QuestionType.ARGMAX_ARGMIN:
            extremes = [max(s.values) if plan.find_max else min(s.values) for s in spec.series]
            if len(set(extremes)) != len(extremes):
                return VerificationCheckResult(passed=False, detail="Tie across scatter series extrema.")
    else:
        if spec.chart_type == ChartType.STACKED_BAR and plan.stacked_total_mode:
            vals = [round(sum(s.values[i] for s in spec.series), 4) for i in range(len(spec.categories))]
        else:
            vals = [round(v, 4) for v in spec.series[plan.series_idx].values]

        if question_type in (QuestionType.ARGMAX_ARGMIN, QuestionType.RANK_K) and len(set(vals)) != len(vals):
            return VerificationCheckResult(passed=False, detail="Duplicate values forbid unambiguous ranking.")

        if question_type == QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS:
            jumps = [round(abs(vals[i + 1] - vals[i]), 4) for i in range(len(vals) - 1)]
            max_j = max(jumps)
            if jumps.count(max_j) > 1:
                return VerificationCheckResult(passed=False, detail="Tie for largest period-to-period change.")

    if res.answer_type == AnswerType.MULTIPLE_CHOICE:
        if len(res.choices) != 4:
            return VerificationCheckResult(passed=False, detail=f"Expected 4 choices, got {len(res.choices)}.")
        texts = [c.text.strip().lower() for c in res.choices]
        if len(set(texts)) != 4:
            return VerificationCheckResult(passed=False, detail="Duplicate text among multiple-choice options.")
        labels = [c.label for c in res.choices]
        if str(res.reference_answer) not in labels:
            return VerificationCheckResult(passed=False, detail="Reference letter missing from choices.")

    margin_res = check_margins(spec, question_type)
    if not margin_res.passed:
        return margin_res

    return VerificationCheckResult(
        passed=True,
        detail=f"Uniqueness verified and {margin_res.detail}",
        metrics=margin_res.metrics,
    )
