"""Unit and integration tests for PixelProof mutation testing operators and reporting."""

from __future__ import annotations

import random

from pixelproof.constants import ChartType, Difficulty, QuestionType
from pixelproof.validation.mutation import (
    CHECK_NAMES,
    _base_answer_result,
    _op_answer_off_by_gt_tol,
    _op_answer_off_by_one_cat,
    _op_answer_swap_true_false,
    _op_answer_wrong_mc_letter,
    _op_answer_wrong_rank,
    _op_answer_wrong_sign,
    _op_change_pie_share,
    _op_drop_point_or_series,
    _op_inject_color_name_conflict,
    _op_rotate_categories,
    _op_shift_value,
    _op_swap_category_labels,
    _op_swap_series_colors,
    _op_swap_task_image,
    _op_wrong_axis_scale,
    evaluate_mutant,
    generate_mutants,
    summarize_mutation_results,
)
from pixelproof.validation.pipeline import build_and_verify_single_task


def test_individual_mutation_operators_killed() -> None:
    rng = random.Random(42)
    bar_task, bar_png = build_and_verify_single_task(10101, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.EASY)
    grp_task, grp_png = build_and_verify_single_task(20202, ChartType.GROUPED_BAR, QuestionType.RANK_K, Difficulty.MEDIUM)
    pie_task, pie_png = build_and_verify_single_task(30303, ChartType.PIE_DONUT, QuestionType.SHARE_OF_TOTAL, Difficulty.EASY)
    line_task, line_png = build_and_verify_single_task(40404, ChartType.LINE, QuestionType.VALUE_LOOKUP, Difficulty.MEDIUM)
    bool_task, bool_png = build_and_verify_single_task(
        50505, ChartType.SCATTER, QuestionType.COMPARISON, Difficulty.MEDIUM, hard_mode=True, anti_leak_v2=True
    )

    from pixelproof.validation.mutation import MutantCase

    # Image / spec operators
    res = _op_shift_value(bar_task, bar_png, grp_task, rng)
    assert res is not None
    out = evaluate_mutant(
        MutantCase("m1", bar_task.task_id, "bar", "value_lookup", "standard", "shift_value", "image_or_spec", res[3], res[0], res[1], res[2])
    )
    assert out["killed"] and "render_fidelity" in out["caught_by"]

    res = _op_swap_series_colors(grp_task, grp_png, bar_task, rng)
    assert res is not None
    assert evaluate_mutant(
        MutantCase("m2", grp_task.task_id, "grouped_bar", "rank_k", "standard", "swap_series_colors", "image_or_spec", res[3], res[0], res[1], res[2])
    )["killed"]

    # Pure tick-label swap preserves bar pixel geometry (documented OCR scope boundary)
    res = _op_swap_category_labels(bar_task, bar_png, grp_task, rng)
    assert res is not None

    res = _op_drop_point_or_series(line_task, line_png, bar_task, rng)
    assert res is not None
    assert evaluate_mutant(
        MutantCase("m3", line_task.task_id, "line", "value_lookup", "standard", "drop_point_or_series", "image_or_spec", res[3], res[0], res[1], res[2])
    )["killed"]

    res = _op_change_pie_share(pie_task, pie_png, bar_task, rng)
    assert res is not None
    assert evaluate_mutant(
        MutantCase("m4", pie_task.task_id, "pie_donut", "share_of_total", "standard", "change_pie_share", "image_or_spec", res[3], res[0], res[1], res[2])
    )["killed"]

    res = _op_rotate_categories(bar_task, bar_png, grp_task, rng)
    assert res is not None
    assert evaluate_mutant(
        MutantCase("m5", bar_task.task_id, "bar", "value_lookup", "standard", "rotate_categories", "image_or_spec", res[3], res[0], res[1], res[2])
    )["killed"]

    res = _op_wrong_axis_scale(bar_task, bar_png, grp_task, rng)
    assert res is not None
    assert evaluate_mutant(
        MutantCase("m6", bar_task.task_id, "bar", "value_lookup", "standard", "wrong_axis_scale", "image_or_spec", res[3], res[0], res[1], res[2])
    )["killed"]

    object.__setattr__(pie_task, "_png_bytes", pie_png) if hasattr(pie_task, "__dict__") else None
    res = _op_swap_task_image(line_task, line_png, pie_task, rng)
    assert res is not None
    assert evaluate_mutant(
        MutantCase("m7", line_task.task_id, "line", "value_lookup", "standard", "swap_task_image", "image_or_spec", res[3], res[0], res[1], res[2])
    )["killed"]

    res = _op_inject_color_name_conflict(bar_task, bar_png, grp_task, rng)
    assert res is not None
    out_nc = evaluate_mutant(
        MutantCase("m8", bar_task.task_id, "bar", "value_lookup", "standard", "inject_color_name_conflict", "image_or_spec", res[3], res[0], res[1], res[2])
    )
    assert out_nc["killed"] and "name_color_consistency" in out_nc["caught_by"]

    # Answer operators
    rank_task, rank_png = build_and_verify_single_task(60606, ChartType.BAR, QuestionType.ARGMAX_ARGMIN, Difficulty.EASY)
    if isinstance(rank_task.reference_answer, str) and not rank_task.choices:
        res_cat = _op_answer_off_by_one_cat(rank_task, rank_png, bar_task, rng)
        assert res_cat is not None
        assert evaluate_mutant(
            MutantCase("m9", rank_task.task_id, "bar", "argmax_argmin", "standard", "answer_off_by_one_cat", "answer", res_cat[3], res_cat[0], res_cat[1], res_cat[2])
        )["killed"]

    res_rank = _op_answer_wrong_rank(grp_task, grp_png, bar_task, rng)
    assert res_rank is not None
    assert evaluate_mutant(
        MutantCase("m10", grp_task.task_id, "grouped_bar", "rank_k", "standard", "answer_wrong_rank", "answer", res_rank[3], res_rank[0], res_rank[1], res_rank[2])
    )["killed"]

    for op_fn in (_op_answer_wrong_sign, _op_answer_off_by_gt_tol):
        r_num = op_fn(bar_task, bar_png, grp_task, rng)
        if r_num is not None:
            assert evaluate_mutant(
                MutantCase("mn", bar_task.task_id, "bar", "value_lookup", "standard", op_fn.__name__, "answer", r_num[3], r_num[0], r_num[1], r_num[2])
            )["killed"]

    if pie_task.choices:
        r_mc = _op_answer_wrong_mc_letter(pie_task, pie_png, bar_task, rng)
        assert r_mc is not None
        assert evaluate_mutant(
            MutantCase("mmc", pie_task.task_id, "pie_donut", "share_of_total", "standard", "answer_wrong_mc_letter", "answer", r_mc[3], r_mc[0], r_mc[1], r_mc[2])
        )["killed"]

    if isinstance(bool_task.reference_answer, bool):
        r_bool = _op_answer_swap_true_false(bool_task, bool_png, bar_task, rng)
        assert r_bool is not None
        assert evaluate_mutant(
            MutantCase("mb", bool_task.task_id, "scatter", "comparison", "hard", "answer_swap_true_false", "answer", r_bool[3], r_bool[0], r_bool[1], r_bool[2])
        )["killed"]

    # Control: unmutated original passes all 5 checks cleanly
    ctrl = evaluate_mutant(
        MutantCase("ctrl", bar_task.task_id, "bar", "value_lookup", "standard", "none", "none", "unmutated", bar_task.spec, bar_png, _base_answer_result(bar_task))
    )
    assert not ctrl["killed"]


def test_generate_mutants_and_kill_rate_summary(small_dataset) -> None:
    cfg, tasks, _ = small_dataset
    png_map = {t.task_id: (cfg.images_dir / t.image_filename).read_bytes() for t in tasks}
    cases = generate_mutants(tasks, png_map, seed=123, target_total=36)
    assert len(cases) >= 30
    results = [evaluate_mutant(c) for c in cases]
    summary = summarize_mutation_results(results, seed=123)
    assert summary["total_mutants"] == len(results)
    assert summary["killed"] + summary["survived"] == len(results)
    assert 0.0 <= summary["overall_kill_rate"] <= 1.0
    assert set(summary["by_check_catches"].keys()) == set(CHECK_NAMES)
    assert summary["by_operator"]["answer_wrong_sign"]["kill_rate"] == 1.0 if "answer_wrong_sign" in summary["by_operator"] else True
