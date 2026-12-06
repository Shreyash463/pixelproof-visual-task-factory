"""Mutation testing engine for PixelProof's five independent verification checks."""

from __future__ import annotations

import copy
import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from pixelproof.constants import AnswerType, ChartType, QuestionType
from pixelproof.generator.renderers.base import render_chart_to_bytes
from pixelproof.models import ChartSpec, ChoiceOption, Task, VerificationCheckResult
from pixelproof.questions.answers import AnswerResult, compute_answer
from pixelproof.validation.differential import check_differential
from pixelproof.validation.name_color import check_name_color_consistency
from pixelproof.validation.pipeline import _answers_match_within_tolerance
from pixelproof.validation.render_fidelity import verify_render_fidelity
from pixelproof.validation.uniqueness import check_uniqueness_and_margin

CHECK_NAMES: tuple[str, ...] = (
    "render_fidelity",
    "answer_recomputed",
    "differential_check",
    "uniqueness_and_margin",
    "name_color_consistency",
)


@dataclass(frozen=True)
class MutantCase:
    """A single deliberately broken (task, image, spec, answer) test case."""

    mutant_id: str
    parent_task_id: str
    chart_type: str
    question_type: str
    split: str
    operator: str
    category: str  # "image_or_spec" or "answer"
    description: str
    spec: ChartSpec
    png_bytes: bytes
    candidate_ans: AnswerResult


def _base_answer_result(task: Task) -> AnswerResult:
    """Reconstruct AnswerResult for a verified Task preserving its plan and values."""
    computed = compute_answer(task.spec, task.question_type)
    return AnswerResult(
        answer_type=task.answer_type,
        reference_answer=task.reference_answer,
        tolerance=task.tolerance,
        rationale=task.rationale,
        choices=list(task.choices),
        plan=computed.plan,
    )


def _op_shift_value(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Shift a plotted value by 8-18% of axis span in the rendered PNG only."""
    spec = copy.deepcopy(task.spec)
    if spec.chart_type == ChartType.PIE_DONUT:
        return None
    opts = spec.render_options
    span = max(1e-6, opts.y_max - opts.y_min)
    shift_frac = rng.uniform(0.08, 0.18)
    delta = span * shift_frac
    ser_idx = 0
    cat_idx = rng.randrange(len(spec.series[ser_idx].values))
    old_val = spec.series[ser_idx].values[cat_idx]
    new_val = old_val + delta if old_val + delta <= opts.y_max * 0.96 else max(opts.y_min + 1e-3, old_val - delta)
    if abs(new_val - old_val) < span * 0.05:
        return None
    spec.series[ser_idx].values[cat_idx] = round(new_val, 3)
    mut_png = render_chart_to_bytes(spec)
    return (
        copy.deepcopy(task.spec),
        mut_png,
        _base_answer_result(task),
        f"Shifted series[0].values[{cat_idx}] in PNG from {old_val:.2f} to {new_val:.2f} ({shift_frac*100:.1f}% span).",
    )


def _op_swap_series_colors(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Swap two series colors in the rendered PNG on multi-series charts."""
    if len(task.spec.series) < 2:
        return None
    spec = copy.deepcopy(task.spec)
    c0, c1 = spec.series[0].color, spec.series[1].color
    if c0 == c1:
        return None
    spec.series[0].color, spec.series[1].color = c1, c0
    mut_png = render_chart_to_bytes(spec)
    return (
        copy.deepcopy(task.spec),
        mut_png,
        _base_answer_result(task),
        f"Swapped rendered PNG colors between '{spec.series[0].name}' ({c0}) and '{spec.series[1].name}' ({c1}).",
    )


def _op_swap_category_labels(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Swap two category tick labels on the rendered PNG while keeping bar heights fixed."""
    if len(task.spec.categories) < 2 or task.chart_type == ChartType.SCATTER:
        return None
    spec = copy.deepcopy(task.spec)
    i, j = 0, len(spec.categories) - 1
    spec.categories[i], spec.categories[j] = spec.categories[j], spec.categories[i]
    mut_png = render_chart_to_bytes(spec)
    return (
        copy.deepcopy(task.spec),
        mut_png,
        _base_answer_result(task),
        f"Swapped rendered PNG tick labels '{task.spec.categories[i]}' and '{task.spec.categories[j]}' without moving data.",
    )


def _op_drop_point_or_series(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Drop a scatter point or zero/omit a series in the rendered PNG."""
    spec = copy.deepcopy(task.spec)
    if spec.chart_type == ChartType.SCATTER:
        if len(spec.series[0].values) < 4:
            return None
        spec.series[0].values = spec.series[0].values[:-1]
        if spec.series[0].x_values:
            spec.series[0].x_values = spec.series[0].x_values[:-1]
        desc = "Dropped the last scatter point from series[0] in rendered PNG."
    elif len(spec.series) >= 2:
        dropped_name = spec.series[-1].name
        spec.series = spec.series[:-1]
        if len(spec.series) < 2 and spec.render_options.secondary_y_min is not None:
            spec.render_options.secondary_y_min = None
            spec.render_options.secondary_y_max = None
            spec.secondary_y_label = None
        desc = f"Dropped series '{dropped_name}' from rendered PNG."
    else:
        idx = rng.randrange(len(spec.series[0].values))
        if spec.chart_type == ChartType.PIE_DONUT:
            spec.series[0].values[idx] = 0.0
            desc = f"Zeroed slice '{spec.categories[idx]}' in rendered pie PNG."
        else:
            spec.series[0].values[idx] = spec.render_options.y_min
            desc = f"Dropped bar/point at category[{idx}] down to baseline in rendered PNG."
    mut_png = render_chart_to_bytes(spec)
    return copy.deepcopy(task.spec), mut_png, _base_answer_result(task), desc


def _op_change_pie_share(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Perturb two pie/donut slice shares by 8-14pp while keeping 100% sum in PNG."""
    if task.chart_type != ChartType.PIE_DONUT or len(task.spec.series[0].values) < 2:
        return None
    spec = copy.deepcopy(task.spec)
    vals = list(spec.series[0].values)
    max_i = max(range(len(vals)), key=lambda i: vals[i])
    min_i = min(range(len(vals)), key=lambda i: vals[i])
    if max_i == min_i:
        return None
    shift = round(min(12.0, max(7.0, vals[max_i] * 0.35)), 2)
    vals[max_i] = round(vals[max_i] - shift, 2)
    vals[min_i] = round(vals[min_i] + shift, 2)
    spec.series[0].values = vals
    mut_png = render_chart_to_bytes(spec)
    return (
        copy.deepcopy(task.spec),
        mut_png,
        _base_answer_result(task),
        f"Perturbed pie slice shares by {shift}pp in rendered PNG.",
    )


def _op_rotate_categories(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Rotate categories and their plotted values by 1 position in rendered PNG."""
    if task.chart_type == ChartType.SCATTER or len(task.spec.categories) < 3:
        return None
    spec = copy.deepcopy(task.spec)
    spec.categories = spec.categories[1:] + spec.categories[:1]
    for s in spec.series:
        s.values = s.values[1:] + s.values[:1]
    mut_png = render_chart_to_bytes(spec)
    return (
        copy.deepcopy(task.spec),
        mut_png,
        _base_answer_result(task),
        "Rotated category and bar/line order by 1 slot in rendered PNG.",
    )


def _op_wrong_axis_scale(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Render PNG with altered y_min / y_max scale mismatching task.spec."""
    if task.chart_type == ChartType.PIE_DONUT:
        return None
    spec = copy.deepcopy(task.spec)
    opts = spec.render_options
    span = max(1e-6, opts.y_max - opts.y_min)
    opts.y_max = round(opts.y_max + 0.35 * span, 2)
    mut_png = render_chart_to_bytes(spec)
    return (
        copy.deepcopy(task.spec),
        mut_png,
        _base_answer_result(task),
        f"Rendered PNG with stretched y_max={opts.y_max} vs spec y_max={task.spec.render_options.y_max}.",
    )


def _op_swap_task_image(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Replace PNG image with another verified task's PNG."""
    if donor.task_id == task.task_id:
        return None
    donor_bytes = getattr(donor, "_png_bytes", None)
    if not donor_bytes:
        return None
    return (
        copy.deepcopy(task.spec),
        donor_bytes,
        _base_answer_result(task),
        f"Replaced image with donor task {donor.task_id} ({donor.chart_type.value}).",
    )


def _op_inject_color_name_conflict(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Mutate spec label to contain a forbidden color word violating name_color_consistency."""
    spec = copy.deepcopy(task.spec)
    if spec.categories:
        spec.categories[0] = f"Red {spec.categories[0]}"
        msg = f"Injected color token into spec.categories[0] ('{spec.categories[0]}')."
    elif spec.series:
        spec.series[0].name = f"Blue {spec.series[0].name}"
        msg = f"Injected color token into spec.series[0].name ('{spec.series[0].name}')."
    else:
        return None
    return spec, png_bytes, _base_answer_result(task), msg


# ---------------- Answer Mutation Operators ----------------


def _op_answer_off_by_one_cat(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Replace categorical/string answer with another category or series name."""
    ans = _base_answer_result(task)
    if ans.answer_type != AnswerType.CATEGORICAL or not isinstance(ans.reference_answer, str):
        return None
    pool = (
        [s.name for s in task.spec.series]
        if task.chart_type == ChartType.SCATTER
        else list(task.spec.categories)
    )
    others = [p for p in pool if p != ans.reference_answer]
    if not others:
        return None
    wrong = others[rng.randrange(len(others))]
    ans = replace(ans, reference_answer=wrong)
    return copy.deepcopy(task.spec), png_bytes, ans, f"Replaced categorical answer '{task.reference_answer}' with '{wrong}'."


def _op_answer_wrong_sign(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Flip sign or invert numeric value so sign/direction is wrong."""
    ans = _base_answer_result(task)
    if ans.answer_type != AnswerType.NUMERIC or not isinstance(ans.reference_answer, (int, float)):
        return None
    orig = float(ans.reference_answer)
    wrong = -orig if abs(orig) >= 1.0 else -round(orig + 5.0, 2)
    ans = replace(ans, reference_answer=round(wrong, 2))
    return copy.deepcopy(task.spec), png_bytes, ans, f"Flipped numeric answer sign from {orig} to {ans.reference_answer}."


def _op_answer_wrong_rank(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Replace argmax/argmin/rank_k answer with an adjacent rank."""
    if task.question_type not in (QuestionType.RANK_K, QuestionType.ARGMAX_ARGMIN):
        return None
    ans = _base_answer_result(task)
    if ans.answer_type == AnswerType.MULTIPLE_CHOICE and ans.choices:
        others = [c.label for c in ans.choices if c.label != str(ans.reference_answer)]
        if not others:
            return None
        ans = replace(ans, reference_answer=others[0])
        return copy.deepcopy(task.spec), png_bytes, ans, f"Replaced MC rank letter '{task.reference_answer}' with '{others[0]}'."
    if isinstance(ans.reference_answer, str):
        pool = [c for c in task.spec.categories if c != ans.reference_answer]
        if not pool:
            return None
        ans = replace(ans, reference_answer=pool[0])
        return copy.deepcopy(task.spec), png_bytes, ans, f"Replaced rank answer '{task.reference_answer}' with '{pool[0]}'."
    return None


def _op_answer_off_by_gt_tol(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Perturb numeric answer by more than tolerance."""
    ans = _base_answer_result(task)
    if ans.answer_type != AnswerType.NUMERIC or not isinstance(ans.reference_answer, (int, float)):
        return None
    orig = float(ans.reference_answer)
    tol = float(ans.tolerance or 0.0)
    span = max(1e-6, task.spec.render_options.y_max - task.spec.render_options.y_min)
    bump = max(tol * 2.5 + 1.0, span * 0.08, 2.0)
    wrong = round(orig + bump, 2)
    ans = replace(ans, reference_answer=wrong)
    return copy.deepcopy(task.spec), png_bytes, ans, f"Perturbed numeric answer from {orig} to {wrong} (tol={tol})."


def _op_answer_wrong_mc_letter(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Replace correct MC letter with an incorrect option letter."""
    ans = _base_answer_result(task)
    if ans.answer_type != AnswerType.MULTIPLE_CHOICE or len(ans.choices) < 2:
        return None
    others: list[ChoiceOption] = [c for c in ans.choices if c.label != str(ans.reference_answer)]
    if not others:
        return None
    pick = others[rng.randrange(len(others))]
    ans = replace(ans, reference_answer=pick.label)
    return copy.deepcopy(task.spec), png_bytes, ans, f"Swapped MC letter from '{task.reference_answer}' to '{pick.label}'."


def _op_answer_swap_true_false(
    task: Task, png_bytes: bytes, donor: Task, rng: random.Random
) -> tuple[ChartSpec, bytes, AnswerResult, str] | None:
    """Flip boolean reference answer True <-> False."""
    ans = _base_answer_result(task)
    if ans.answer_type != AnswerType.BOOLEAN or not isinstance(ans.reference_answer, bool):
        return None
    ans = replace(ans, reference_answer=not ans.reference_answer)
    return copy.deepcopy(task.spec), png_bytes, ans, f"Flipped boolean answer from {task.reference_answer} to {ans.reference_answer}."


OperatorFn = Callable[
    [Task, bytes, Task, random.Random],
    tuple[ChartSpec, bytes, AnswerResult, str] | None,
]

MUTATION_OPERATORS: list[tuple[str, str, OperatorFn]] = [
    ("shift_value", "image_or_spec", _op_shift_value),
    ("swap_series_colors", "image_or_spec", _op_swap_series_colors),
    ("swap_category_labels", "image_or_spec", _op_swap_category_labels),
    ("drop_point_or_series", "image_or_spec", _op_drop_point_or_series),
    ("change_pie_share", "image_or_spec", _op_change_pie_share),
    ("rotate_categories", "image_or_spec", _op_rotate_categories),
    ("wrong_axis_scale", "image_or_spec", _op_wrong_axis_scale),
    ("swap_task_image", "image_or_spec", _op_swap_task_image),
    ("inject_color_name_conflict", "image_or_spec", _op_inject_color_name_conflict),
    ("answer_off_by_one_cat", "answer", _op_answer_off_by_one_cat),
    ("answer_wrong_sign", "answer", _op_answer_wrong_sign),
    ("answer_wrong_rank", "answer", _op_answer_wrong_rank),
    ("answer_off_by_gt_tol", "answer", _op_answer_off_by_gt_tol),
    ("answer_wrong_mc_letter", "answer", _op_answer_wrong_mc_letter),
    ("answer_swap_true_false", "answer", _op_answer_swap_true_false),
]


def evaluate_mutant(case: MutantCase) -> dict[str, Any]:
    """Run all five independent verification checks on one MutantCase."""
    qt = QuestionType(case.question_type)
    fidelity_res, recovered_spec, _ = verify_render_fidelity(case.spec, case.png_bytes)

    recomputed_ans = compute_answer(recovered_spec, qt)
    recomputed_ok = fidelity_res.passed and _answers_match_within_tolerance(
        case.candidate_ans, recomputed_ans
    )
    recomputed_res = VerificationCheckResult(
        passed=recomputed_ok,
        detail=(
            f"Recomputed ({recomputed_ans.reference_answer}) vs candidate ({case.candidate_ans.reference_answer})."
        ),
    )

    diff_res = check_differential(case.spec, qt, case.candidate_ans)
    uniq_res = check_uniqueness_and_margin(case.spec, qt, case.candidate_ans)
    color_res = check_name_color_consistency(case.spec)

    checks = {
        "render_fidelity": fidelity_res.passed,
        "answer_recomputed": recomputed_res.passed,
        "differential_check": diff_res.passed,
        "uniqueness_and_margin": uniq_res.passed,
        "name_color_consistency": color_res.passed,
    }
    caught_by = [name for name, passed in checks.items() if not passed]
    killed = len(caught_by) > 0
    return {
        "mutant_id": case.mutant_id,
        "parent_task_id": case.parent_task_id,
        "chart_type": case.chart_type,
        "question_type": case.question_type,
        "split": case.split,
        "operator": case.operator,
        "category": case.category,
        "description": case.description,
        "killed": killed,
        "caught_by": caught_by,
        "checks": checks,
        "max_pixel_error_ratio": fidelity_res.metrics.get("max_error_ratio"),
    }


def generate_mutants(
    tasks: list[Task],
    png_map: dict[str, bytes],
    *,
    seed: int = 20261206,
    target_total: int = 330,
) -> list[MutantCase]:
    """Generate a deterministic, stratified corpus of >= target_total MutantCases."""
    rng = random.Random(seed)
    # Attach temporary png reference only on copies for donor image swaps cleanly
    shuffled = list(tasks)
    rng.shuffle(shuffled)

    donor_by_id: dict[str, Task] = {}
    for t in shuffled:
        if t.task_id in png_map:
            t_copy = copy.copy(t)
            object.__setattr__(t_copy, "_png_bytes", png_map[t.task_id]) if hasattr(t_copy, "__dict__") else None
            donor_by_id[t.task_id] = t_copy

    cases: list[MutantCase] = []
    # Aim for balanced per-operator coverage (~20-26 per applicable operator)
    per_op_cap = max(18, (target_total // len(MUTATION_OPERATORS)) + 6)
    op_counts = {op_name: 0 for op_name, _, _ in MUTATION_OPERATORS}

    for pass_round in range(4):
        ordered_tasks = list(shuffled)
        rng.shuffle(ordered_tasks)
        for idx, task in enumerate(ordered_tasks):
            if task.task_id not in png_map:
                continue
            png = png_map[task.task_id]
            donor_cand = ordered_tasks[(idx + 7 + pass_round * 13) % len(ordered_tasks)]
            # Prefer a visually distinct donor chart type/task
            if donor_cand.task_id == task.task_id and len(ordered_tasks) > 1:
                donor_cand = ordered_tasks[(idx + 1) % len(ordered_tasks)]
            donor_with_bytes = donor_by_id.get(donor_cand.task_id, donor_cand)
            if not getattr(donor_with_bytes, "_png_bytes", None) and donor_cand.task_id in png_map:
                # Fallback clean holder
                class _DonorProxy:
                    def __init__(self, orig: Task, b: bytes) -> None:
                        self.task_id = orig.task_id
                        self.chart_type = orig.chart_type
                        self._png_bytes = b

                donor_with_bytes = _DonorProxy(donor_cand, png_map[donor_cand.task_id])  # type: ignore[assignment]

            for op_name, category, op_fn in MUTATION_OPERATORS:
                if op_counts[op_name] >= per_op_cap and len(cases) >= target_total:
                    continue
                if op_counts[op_name] >= per_op_cap + 6:
                    continue
                res = op_fn(task, png, donor_with_bytes, rng)
                if res is None:
                    continue
                spec_m, png_m, ans_m, desc = res
                op_counts[op_name] += 1
                mid = f"mut_{len(cases) + 1:04d}_{op_name}"
                cases.append(
                    MutantCase(
                        mutant_id=mid,
                        parent_task_id=task.task_id,
                        chart_type=task.chart_type.value,
                        question_type=task.question_type.value,
                        split=task.split,
                        operator=op_name,
                        category=category,
                        description=desc,
                        spec=spec_m,
                        png_bytes=png_m,
                        candidate_ans=ans_m,
                    )
                )
            if len(cases) >= target_total and min(op_counts.values()) >= 12:
                break
        if len(cases) >= target_total:
            break

    return cases


def summarize_mutation_results(results: list[dict[str, Any]], *, seed: int) -> dict[str, Any]:
    """Compute overall, per-operator, per-check, and per-chart-type kill rates."""
    total = len(results)
    killed = sum(1 for r in results if r["killed"])
    survivors = [r for r in results if not r["killed"]]

    by_operator: dict[str, dict[str, Any]] = {}
    for op_name, category, _ in MUTATION_OPERATORS:
        sub = [r for r in results if r["operator"] == op_name]
        if not sub:
            continue
        k_sub = sum(1 for r in sub if r["killed"])
        per_check = {
            chk: sum(1 for r in sub if chk in r["caught_by"])
            for chk in CHECK_NAMES
        }
        by_operator[op_name] = {
            "category": category,
            "total": len(sub),
            "killed": k_sub,
            "survived": len(sub) - k_sub,
            "kill_rate": round(k_sub / len(sub), 4),
            "caught_by_check": per_check,
        }

    by_check_catches = {
        chk: sum(1 for r in results if chk in r["caught_by"])
        for chk in CHECK_NAMES
    }

    by_chart_type: dict[str, dict[str, Any]] = {}
    for ct in sorted({r["chart_type"] for r in results}):
        sub = [r for r in results if r["chart_type"] == ct]
        k_ct = sum(1 for r in sub if r["killed"])
        by_chart_type[ct] = {
            "total": len(sub),
            "killed": k_ct,
            "kill_rate": round(k_ct / max(1, len(sub)), 4),
        }

    return {
        "seed": seed,
        "total_mutants": total,
        "killed": killed,
        "survived": len(survivors),
        "overall_kill_rate": round(killed / max(1, total), 4),
        "by_operator": by_operator,
        "by_check_catches": by_check_catches,
        "by_chart_type": by_chart_type,
        "survivors": survivors,
    }
