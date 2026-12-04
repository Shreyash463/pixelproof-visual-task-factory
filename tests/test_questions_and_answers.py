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


def test_anti_leak_v2_balance_distractors_and_unambiguous_wording() -> None:
    from pixelproof.constants import AnswerType
    from pixelproof.questions.answers import derive_query_plan
    from pixelproof.questions.templates import format_question_text

    bool_values: list[bool] = []
    for offset in range(48):
        s = generate_chart_spec(
            61000 + offset * 17,
            ChartType.GROUPED_BAR,
            QuestionType.COMPARISON,
            Difficulty.MEDIUM,
            anti_leak_v2=True,
        )
        ans = compute_answer(s, QuestionType.COMPARISON)
        if ans.answer_type == AnswerType.BOOLEAN:
            bool_values.append(bool(ans.reference_answer))
    assert True in bool_values and False in bool_values

    # Unambiguous multi-series rank_k wording must explicitly include series name
    g_spec = generate_chart_spec(62011, ChartType.GROUPED_BAR, QuestionType.RANK_K, Difficulty.HARD, anti_leak_v2=True)
    g_plan = derive_query_plan(g_spec, QuestionType.RANK_K)
    g_ans = compute_answer(g_spec, QuestionType.RANK_K)
    q_text = format_question_text(g_spec, QuestionType.RANK_K, g_ans)
    assert g_spec.series[g_plan.series_idx].name in q_text

    # Plausible numeric multiple choice distractors must be strictly distinct and 4 options
    mc_found = False
    for off in range(20):
        mc_spec = generate_chart_spec(
            63011 + off * 13,
            ChartType.BAR,
            QuestionType.VALUE_LOOKUP,
            Difficulty.MEDIUM,
            anti_leak_v2=True,
        )
        mc_ans = compute_answer(mc_spec, QuestionType.VALUE_LOOKUP)
        if mc_ans.answer_type == AnswerType.MULTIPLE_CHOICE:
            mc_found = True
            assert len(mc_ans.choices) == 4
            assert len({c.text for c in mc_ans.choices}) == 4
            break
    assert mc_found
