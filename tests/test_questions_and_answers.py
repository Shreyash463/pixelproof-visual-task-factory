"""Tests for pure question answer functions, tolerances, and differential checks."""

from __future__ import annotations

from pixelproof.constants import ChartType, Difficulty, QuestionType
from pixelproof.generator.specs import generate_chart_spec
from pixelproof.questions.answers import compute_answer, numeric_tolerance
from pixelproof.questions.types import CHART_QUESTION_COMPATIBILITY, valid_difficulties_for_question
from pixelproof.validation.differential import check_differential


def test_pure_answer_and_differential_across_all_chart_question_pairs() -> None:
    seed = 55001
    for ct in ChartType:
        for qt in CHART_QUESTION_COMPATIBILITY[ct]:
            seed += 17
            diff = valid_difficulties_for_question(qt)[0]
            spec = generate_chart_spec(seed, ct, qt, diff)
            res1 = compute_answer(spec, qt)
            res2 = compute_answer(spec, qt)
            assert res1.reference_answer == res2.reference_answer
            assert res1.rationale
            diff_check = check_differential(spec, qt, res1)
            assert diff_check.passed, f"Differential failed for {ct}/{qt}: {diff_check.detail}"


def test_numeric_tolerance_formula() -> None:
    spec = generate_chart_spec(10021, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.EASY)
    opts = spec.render_options
    expected = max(0.5 * opts.y_minor_step, 0.01 * (opts.y_max - opts.y_min))
    assert numeric_tolerance(spec, 0, QuestionType.VALUE_LOOKUP) == round(expected, 4)
    assert numeric_tolerance(spec, 0, QuestionType.COUNT_ABOVE_THRESHOLD) == 0.0
