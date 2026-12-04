"""Pure, deterministic reference answer and rationale computation from ChartSpec."""

from __future__ import annotations

import random
from dataclasses import dataclass

from pixelproof.constants import (
    AnswerType,
    ChartType,
    QuestionType,
)
from pixelproof.models import ChartSpec, ChoiceOption


@dataclass(frozen=True)
class QueryPlan:
    """Deterministic query parameters derived purely from ChartSpec."""

    series_idx: int
    other_series_idx: int
    cat_idx_a: int
    cat_idx_b: int
    rank_k: int
    find_max: bool
    stacked_total_mode: bool
    answer_type: AnswerType
    threshold: float


@dataclass(frozen=True)
class AnswerResult:
    """Computed answer, tolerance, choices, and human-readable rationale."""

    answer_type: AnswerType
    reference_answer: str | float | bool
    tolerance: float | None
    choices: list[ChoiceOption]
    rationale: str
    plan: QueryPlan


def _axis_span_and_step(spec: ChartSpec, series_idx: int) -> tuple[float, float]:
    opts = spec.render_options
    if spec.chart_type == ChartType.PIE_DONUT:
        return 100.0, 1.0
    if spec.series[series_idx].secondary_axis and opts.secondary_y_max is not None and opts.secondary_y_min is not None:
        span = opts.secondary_y_max - opts.secondary_y_min
        step = opts.secondary_y_minor_step or 5.0
        return span, step
    span = opts.y_max - opts.y_min
    step = opts.y_minor_step
    return span, step


def numeric_tolerance(spec: ChartSpec, series_idx: int, question_type: QuestionType) -> float:
    """Return numeric tolerance: max(0.5 * minor_step, 1% of axis span), or question-specific exact/pct rule."""
    if question_type == QuestionType.COUNT_ABOVE_THRESHOLD:
        return 0.0
    if question_type == QuestionType.RATIO_OR_PERCENT_CHANGE:
        return 2.0  # percentage points
    if question_type == QuestionType.SHARE_OF_TOTAL or spec.chart_type == ChartType.PIE_DONUT:
        return 1.5  # percentage points
    span, step = _axis_span_and_step(spec, series_idx)
    base_tol = max(0.5 * step, 0.01 * span)
    if spec.render_options.log_scale:
        return max(base_tol, 0.05 * span)
    if question_type == QuestionType.SUM_OR_TOTAL:
        return max(base_tol, 0.02 * span)
    return round(base_tol, 4)


def derive_query_plan(spec: ChartSpec, question_type: QuestionType) -> QueryPlan:
    """Derive deterministic query targets strictly from spec.seed and spec structure."""
    rng = random.Random(spec.seed ^ 0x5F3759DF)
    n_series = len(spec.series)
    n_cats = len(spec.categories)

    series_idx = rng.randrange(n_series) if n_series > 1 else 0
    other_series_idx = (series_idx + 1) % n_series if n_series > 1 else 0

    cat_idx_a = rng.randrange(n_cats) if n_cats > 0 else 0
    if n_cats > 1:
        offset = rng.randrange(1, n_cats)
        cat_idx_b = (cat_idx_a + offset) % n_cats
    else:
        cat_idx_b = 0

    rank_k = 2 if n_cats < 4 else rng.choice([2, 3])
    find_max = rng.choice([True, False])
    stacked_total_mode = spec.chart_type == ChartType.STACKED_BAR and question_type in (
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.COMPARISON,
        QuestionType.DIFFERENCE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.COUNT_ABOVE_THRESHOLD,
    )

    if spec.render_options.reference_threshold is not None:
        threshold = spec.render_options.reference_threshold
    else:
        vals = _effective_series_values(spec, series_idx, stacked_total_mode)
        sorted_vals = sorted(vals)
        mid = sorted_vals[len(sorted_vals) // 2]
        _, step = _axis_span_and_step(spec, series_idx)
        threshold = round(round((mid + step * 0.5) / step) * step, 4)

    # Choose answer type deterministically
    roll = rng.random()
    if question_type == QuestionType.TREND_DIRECTION:
        answer_type = AnswerType.MULTIPLE_CHOICE
    elif question_type == QuestionType.COMPARISON:
        answer_type = AnswerType.BOOLEAN if roll < 0.45 else AnswerType.CATEGORICAL
    elif question_type in (
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS,
    ):
        answer_type = AnswerType.MULTIPLE_CHOICE if roll < 0.28 else AnswerType.CATEGORICAL
    else:
        answer_type = AnswerType.MULTIPLE_CHOICE if roll < 0.30 else AnswerType.NUMERIC

    if spec.chart_type == ChartType.SCATTER and question_type in (
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
    ):
        answer_type = AnswerType.BOOLEAN if (question_type == QuestionType.COMPARISON and roll < 0.45) else AnswerType.CATEGORICAL

    # Fix 3 (anti_leak_v2): balance True/False 50/50 for comparison boolean tasks
    if spec.anti_leak_v2 and question_type == QuestionType.COMPARISON and answer_type == AnswerType.BOOLEAN:
        want_true = (spec.seed % 2) == 0
        if spec.chart_type == ChartType.SCATTER:
            max_a = max(spec.series[series_idx].values)
            max_b = max(spec.series[other_series_idx].values)
            if (max_a > max_b) != want_true:
                series_idx, other_series_idx = other_series_idx, series_idx
        elif n_cats > 1:
            vals_chk = _effective_series_values(spec, series_idx, stacked_total_mode)
            if (vals_chk[cat_idx_a] > vals_chk[cat_idx_b]) != want_true:
                cat_idx_a, cat_idx_b = cat_idx_b, cat_idx_a

    return QueryPlan(
        series_idx=series_idx,
        other_series_idx=other_series_idx,
        cat_idx_a=cat_idx_a,
        cat_idx_b=cat_idx_b,
        rank_k=rank_k,
        find_max=find_max,
        stacked_total_mode=stacked_total_mode,
        answer_type=answer_type,
        threshold=threshold,
    )


def _effective_series_values(
    spec: ChartSpec,
    series_idx: int,
    stacked_total_mode: bool,
) -> list[float]:
    if stacked_total_mode and spec.chart_type == ChartType.STACKED_BAR:
        n_cats = len(spec.categories)
        return [round(sum(s.values[i] for s in spec.series), 4) for i in range(n_cats)]
    return [round(v, 4) for v in spec.series[series_idx].values]


def _format_num(val: float) -> float | int:
    if abs(val - round(val)) < 1e-6:
        return int(round(val))
    return round(val, 2)


def _build_numeric_choices(
    correct_val: float,
    distractors: list[float],
    seed: int,
    suffix: str = "",
    grid_step: float | None = None,
) -> tuple[list[ChoiceOption], str]:
    """Build 4 distinct A-D choices from a numeric answer and plausible distractors."""
    rng = random.Random(seed ^ 0xA5A5A5A5)
    unique_vals: list[float] = [round(correct_val, 2)]
    snap_step = grid_step if (grid_step is not None and grid_step > 0) else None
    for d in distractors:
        rd = round(round(d / snap_step) * snap_step, 2) if snap_step else round(d, 2)
        if rd >= 0 and all(abs(rd - u) > max(0.5, abs(correct_val) * 0.03) for u in unique_vals):
            unique_vals.append(rd)
        if len(unique_vals) == 4:
            break

    step_offset = snap_step if snap_step else max(1.0, round(abs(correct_val) * 0.10, 1))
    mult = 1
    while len(unique_vals) < 4:
        cand = round(correct_val + (step_offset * mult * (1 if mult % 2 else -1)), 2)
        if cand >= 0 and all(abs(cand - u) > max(0.5, abs(correct_val) * 0.03) for u in unique_vals):
            unique_vals.append(cand)
        mult += 1

    indexed = list(enumerate(unique_vals))
    rng.shuffle(indexed)
    labels = ("A", "B", "C", "D")
    choices: list[ChoiceOption] = []
    correct_letter = "A"
    for pos, (orig_idx, val) in enumerate(indexed):
        lbl = labels[pos]
        txt = f"{_format_num(val)}{suffix}"
        choices.append(ChoiceOption(label=lbl, text=txt))
        if orig_idx == 0:
            correct_letter = lbl
    return choices, correct_letter


def _build_categorical_choices(
    correct_cat: str,
    pool: list[str],
    seed: int,
) -> tuple[list[ChoiceOption], str]:
    rng = random.Random(seed ^ 0x3C6EF372)
    options = [correct_cat]
    for item in pool:
        if item != correct_cat and item not in options:
            options.append(item)
        if len(options) == 4:
            break
    while len(options) < 4:
        options.append(f"Other Segment {len(options)}")

    indexed = list(enumerate(options))
    rng.shuffle(indexed)
    labels = ("A", "B", "C", "D")
    choices: list[ChoiceOption] = []
    correct_letter = "A"
    for pos, (orig_idx, text) in enumerate(indexed):
        lbl = labels[pos]
        choices.append(ChoiceOption(label=lbl, text=text))
        if orig_idx == 0:
            correct_letter = lbl
    return choices, correct_letter


def _compute_scatter_answer(
    spec: ChartSpec,
    question_type: QuestionType,
    plan: QueryPlan,
) -> AnswerResult:
    s = spec.series[plan.series_idx]
    other = spec.series[plan.other_series_idx]
    x_vals = s.x_values or list(range(len(s.values)))
    y_vals = s.values
    tol = numeric_tolerance(spec, plan.series_idx, question_type)

    if question_type == QuestionType.VALUE_LOOKUP:
        val = max(y_vals) if plan.find_max else min(y_vals)
        kind = "maximum" if plan.find_max else "minimum"
        rationale = f"Inspect {s.name} scatter markers along {spec.y_label}; the {kind} y-value is {_format_num(val)} {spec.units}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            distractors = [max(other.values), min(other.values), sum(y_vals) / len(y_vals)]
            choices, letter = _build_numeric_choices(val, distractors, spec.seed, f" {spec.units}")
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(val), tol, [], rationale, plan)

    if question_type == QuestionType.COMPARISON:
        max_a = max(s.values)
        max_b = max(other.values)
        higher = s.name if max_a > max_b else other.name
        rationale = f"{s.name} peaks at {_format_num(max_a)} {spec.units}, while {other.name} peaks at {_format_num(max_b)} {spec.units}."
        if plan.answer_type == AnswerType.BOOLEAN:
            ans = max_a > max_b
            return AnswerResult(AnswerType.BOOLEAN, ans, None, [], rationale, plan)
        return AnswerResult(AnswerType.CATEGORICAL, higher, None, [], rationale, plan)

    if question_type == QuestionType.ARGMAX_ARGMIN:
        if plan.find_max:
            best = max(spec.series, key=lambda ser: max(ser.values))
            val = max(best.values)
            rationale = f"Across all series, the highest point is in {best.name} at {_format_num(val)} {spec.units}."
        else:
            best = min(spec.series, key=lambda ser: min(ser.values))
            val = min(best.values)
            rationale = f"Across all series, the lowest point is in {best.name} at {_format_num(val)} {spec.units}."
        return AnswerResult(AnswerType.CATEGORICAL, best.name, None, [], rationale, plan)

    if question_type == QuestionType.DIFFERENCE:
        hi, lo = max(y_vals), min(y_vals)
        diff = round(hi - lo, 2)
        rationale = f"For {s.name}, highest y is {_format_num(hi)} and lowest y is {_format_num(lo)}; range = {_format_num(diff)} {spec.units}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            distractors = [max(other.values) - min(other.values), hi, diff * 0.7]
            choices, letter = _build_numeric_choices(diff, distractors, spec.seed, f" {spec.units}")
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(diff), tol, [], rationale, plan)

    if question_type == QuestionType.SUM_OR_TOTAL:
        total_pts = sum(len(ser.values) for ser in spec.series)
        rationale = " + ".join(f"{ser.name}: {len(ser.values)}" for ser in spec.series) + f" = {total_pts} points."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            distractors = [len(s.values), total_pts + 2, max(2, total_pts - 3)]
            choices, letter = _build_numeric_choices(float(total_pts), [float(d) for d in distractors], spec.seed)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, total_pts, 0.0, [], rationale, plan)

    if question_type == QuestionType.COUNT_ABOVE_THRESHOLD:
        count = sum(1 for v in y_vals if v > plan.threshold)
        rationale = f"In {s.name}, {count} of {len(y_vals)} points sit above y = {_format_num(plan.threshold)} {spec.units}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            distractors = [count + 1, max(0, count - 1), len(y_vals) - count]
            choices, letter = _build_numeric_choices(float(count), [float(d) for d in distractors], spec.seed)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, count, 0.0, [], rationale, plan)

    # TREND_DIRECTION
    n = len(x_vals)
    mean_x = sum(x_vals) / n
    mean_y = sum(y_vals) / n
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_vals, y_vals, strict=True))
    den = sum((x - mean_x) ** 2 for x in x_vals) or 1.0
    slope = num / den
    span = max(y_vals) - min(y_vals)
    x_span = max(x_vals) - min(x_vals) or 1.0
    norm_slope = slope * x_span / (span or 1.0)
    if norm_slope > 0.35:
        label = "Positive upward correlation"
    elif norm_slope < -0.35:
        label = "Negative downward correlation"
    else:
        label = "Mixed / no strong linear trend"
    choices = [
        ChoiceOption(label="A", text="Positive upward correlation"),
        ChoiceOption(label="B", text="Negative downward correlation"),
        ChoiceOption(label="C", text="Mixed / no strong linear trend"),
        ChoiceOption(label="D", text="All points identical"),
    ]
    letter = next(c.label for c in choices if c.text == label)
    rationale = f"As {spec.x_label} increases in {s.name}, normalized slope is {norm_slope:.2f}, indicating: {label}."
    return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)


def compute_answer(spec: ChartSpec, question_type: QuestionType) -> AnswerResult:
    """Compute exact reference answer, tolerance, choices, and rationale from ChartSpec only."""
    plan = derive_query_plan(spec, question_type)

    if spec.chart_type == ChartType.SCATTER:
        return _compute_scatter_answer(spec, question_type, plan)

    cats = spec.categories
    s = spec.series[plan.series_idx]
    other = spec.series[plan.other_series_idx]
    vals = _effective_series_values(spec, plan.series_idx, plan.stacked_total_mode)
    tol = numeric_tolerance(spec, plan.series_idx, question_type)
    unit_suffix = "%" if spec.chart_type == ChartType.PIE_DONUT else f" {spec.units}"

    if question_type == QuestionType.VALUE_LOOKUP:
        raw_vals = spec.series[plan.series_idx].values
        val = raw_vals[plan.cat_idx_a]
        cat_a = cats[plan.cat_idx_a]
        target_desc = f"{cat_a} ({s.name})" if len(spec.series) > 1 else cat_a
        rationale = f"Reading {target_desc} on the axis gives {_format_num(val)}{unit_suffix}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            distractors = [
                raw_vals[plan.cat_idx_b],
                other.values[plan.cat_idx_a] if len(spec.series) > 1 else raw_vals[(plan.cat_idx_a + 1) % len(cats)],
                val * 1.18,
            ]
            choices, letter = _build_numeric_choices(val, distractors, spec.seed, unit_suffix)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(val), tol, [], rationale, plan)

    if question_type == QuestionType.SHARE_OF_TOTAL:
        total = sum(s.values) or 1.0
        share = round(s.values[plan.cat_idx_a] / total * 100.0, 2)
        cat_a = cats[plan.cat_idx_a]
        rationale = f"{cat_a} has value {_format_num(s.values[plan.cat_idx_a])} out of total {_format_num(total)}, which is {_format_num(share)}%."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            other_share = round(s.values[plan.cat_idx_b] / total * 100.0, 2)
            distractors = [other_share, share + 8.0, max(2.0, share - 7.0)]
            choices, letter = _build_numeric_choices(share, distractors, spec.seed, "%")
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(share), tol, [], rationale, plan)

    if question_type == QuestionType.COMPARISON:
        cat_a, cat_b = cats[plan.cat_idx_a], cats[plan.cat_idx_b]
        va, vb = vals[plan.cat_idx_a], vals[plan.cat_idx_b]
        higher_cat = cat_a if va > vb else cat_b
        rationale = f"{cat_a} = {_format_num(va)}{unit_suffix} vs {cat_b} = {_format_num(vb)}{unit_suffix}; {higher_cat} is higher."
        if plan.answer_type == AnswerType.BOOLEAN:
            return AnswerResult(AnswerType.BOOLEAN, va > vb, None, [], rationale, plan)
        return AnswerResult(AnswerType.CATEGORICAL, higher_cat, None, [], rationale, plan)

    if question_type == QuestionType.ARGMAX_ARGMIN:
        idx = max(range(len(vals)), key=lambda i: vals[i]) if plan.find_max else min(range(len(vals)), key=lambda i: vals[i])
        label = "highest" if plan.find_max else "lowest"
        rationale = f"Comparing all categories, {cats[idx]} has the {label} value at {_format_num(vals[idx])}{unit_suffix}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            choices, letter = _build_categorical_choices(cats[idx], cats, spec.seed)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.CATEGORICAL, cats[idx], None, [], rationale, plan)

    if question_type == QuestionType.RANK_K:
        ordered = sorted(range(len(vals)), key=lambda i: vals[i], reverse=True)
        idx = ordered[plan.rank_k - 1]
        ordinal = {2: "2nd", 3: "3rd"}.get(plan.rank_k, f"{plan.rank_k}th")
        top_summary = ", ".join(f"{cats[i]} ({_format_num(vals[i])})" for i in ordered[:3])
        rationale = f"Descending order: {top_summary}; the {ordinal} highest is {cats[idx]}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            choices, letter = _build_categorical_choices(cats[idx], cats, spec.seed)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.CATEGORICAL, cats[idx], None, [], rationale, plan)

    if question_type == QuestionType.DIFFERENCE:
        cat_a, cat_b = cats[plan.cat_idx_a], cats[plan.cat_idx_b]
        va, vb = vals[plan.cat_idx_a], vals[plan.cat_idx_b]
        diff = round(abs(va - vb), 2)
        rationale = f"|{_format_num(va)} - {_format_num(vb)}| = {_format_num(diff)}{unit_suffix}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            _, step = _axis_span_and_step(spec, plan.series_idx)
            if spec.anti_leak_v2:
                distractors = [max(step, diff - step), diff + step, diff + 2 * step]
                choices, letter = _build_numeric_choices(diff, distractors, spec.seed, unit_suffix, grid_step=step)
            else:
                distractors = [va + vb, abs(va - vb) * 0.65, abs(va - vb) + max(5.0, abs(va - vb) * 0.25)]
                choices, letter = _build_numeric_choices(diff, distractors, spec.seed, unit_suffix)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(diff), tol, [], rationale, plan)

    if question_type == QuestionType.RATIO_OR_PERCENT_CHANGE:
        idx_start = min(plan.cat_idx_a, plan.cat_idx_b)
        idx_end = max(plan.cat_idx_a, plan.cat_idx_b)
        if idx_start == idx_end:
            idx_end = (idx_start + 1) % len(cats)
        v_start = vals[idx_start] or 1.0
        v_end = vals[idx_end]
        pct_change = round((v_end - v_start) / v_start * 100.0, 2)
        rationale = (
            f"From {cats[idx_start]} ({_format_num(v_start)}) to {cats[idx_end]} ({_format_num(v_end)}): "
            f"({v_end} - {v_start}) / {v_start} * 100 = {_format_num(pct_change)}%."
        )
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            distractors = [round((v_start - v_end) / (v_end or 1.0) * 100.0, 2), pct_change + 15.0, pct_change * 0.5]
            choices, letter = _build_numeric_choices(pct_change, distractors, spec.seed, "%")
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(pct_change), tol, [], rationale, plan)

    if question_type == QuestionType.SUM_OR_TOTAL:
        if spec.chart_type == ChartType.STACKED_BAR:
            cat_a = cats[plan.cat_idx_a]
            parts = [ser.values[plan.cat_idx_a] for ser in spec.series]
            total = round(sum(parts), 2)
            rationale = f"Total for {cat_a} across all segments: " + " + ".join(str(_format_num(p)) for p in parts) + f" = {_format_num(total)}{unit_suffix}."
        else:
            cat_a, cat_b = cats[plan.cat_idx_a], cats[plan.cat_idx_b]
            va, vb = vals[plan.cat_idx_a], vals[plan.cat_idx_b]
            total = round(va + vb, 2)
            rationale = f"{cat_a} ({_format_num(va)}) + {cat_b} ({_format_num(vb)}) = {_format_num(total)}{unit_suffix}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            _, step = _axis_span_and_step(spec, plan.series_idx)
            if spec.anti_leak_v2:
                distractors = [max(step, total - step), total + step, total + 2 * step]
                choices, letter = _build_numeric_choices(total, distractors, spec.seed, unit_suffix, grid_step=step)
            else:
                distractors = [total * 0.8, total * 1.22, abs(vals[plan.cat_idx_a] - vals[plan.cat_idx_b])]
                choices, letter = _build_numeric_choices(total, distractors, spec.seed, unit_suffix)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.NUMERIC, _format_num(total), tol, [], rationale, plan)

    if question_type == QuestionType.TREND_DIRECTION:
        diffs = [vals[i + 1] - vals[i] for i in range(len(vals) - 1)]
        pos = sum(1 for d in diffs if d > 0)
        neg = sum(1 for d in diffs if d < 0)
        if spec.anti_leak_v2:
            mid = len(vals) // 2
            is_peak_mid = (
                mid >= 1
                and all(vals[i + 1] > vals[i] for i in range(mid))
                and all(vals[i + 1] < vals[i] for i in range(mid, len(vals) - 1))
            )
            if pos == len(diffs):
                label = "Consistently increasing"
            elif neg == len(diffs):
                label = "Consistently decreasing"
            elif is_peak_mid:
                label = "Peaks mid-series then declines"
            else:
                label = "Fluctuating / mixed"
            choices = [
                ChoiceOption(label="A", text="Consistently increasing"),
                ChoiceOption(label="B", text="Consistently decreasing"),
                ChoiceOption(label="C", text="Peaks mid-series then declines"),
                ChoiceOption(label="D", text="Fluctuating / mixed"),
            ]
        else:
            if pos == len(diffs):
                label = "Consistently increasing"
            elif neg == len(diffs):
                label = "Consistently decreasing"
            elif all(abs(d) < 1e-6 for d in diffs):
                label = "Flat / unchanged"
            else:
                label = "Fluctuating / mixed"
            choices = [
                ChoiceOption(label="A", text="Consistently increasing"),
                ChoiceOption(label="B", text="Consistently decreasing"),
                ChoiceOption(label="C", text="Fluctuating / mixed"),
                ChoiceOption(label="D", text="Flat / unchanged"),
            ]
        letter = next(c.label for c in choices if c.text == label)
        rationale = f"Period-to-period changes show {pos} increases and {neg} decreases across {len(diffs)} intervals: {label}."
        return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)

    if question_type == QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS:
        jumps = [(abs(vals[i + 1] - vals[i]), i) for i in range(len(vals) - 1)]
        best_jump, best_i = max(jumps, key=lambda pair: pair[0])
        pair_label = f"{cats[best_i]} to {cats[best_i + 1]}"
        all_pairs = [f"{cats[i]} to {cats[i + 1]}" for i in range(len(cats) - 1)]
        rationale = f"Largest step change occurs from {pair_label} with magnitude {_format_num(best_jump)}{unit_suffix}."
        if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
            choices, letter = _build_categorical_choices(pair_label, all_pairs, spec.seed)
            return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
        return AnswerResult(AnswerType.CATEGORICAL, pair_label, None, [], rationale, plan)

    # COUNT_ABOVE_THRESHOLD
    count = sum(1 for v in vals if v > plan.threshold)
    matching = [cats[i] for i, v in enumerate(vals) if v > plan.threshold]
    rationale = f"{count} categories exceed {_format_num(plan.threshold)}{unit_suffix}: {', '.join(matching) or 'none'}."
    if plan.answer_type == AnswerType.MULTIPLE_CHOICE:
        distractors = [float(count + 1), float(max(0, count - 1)), float(len(vals) - count)]
        choices, letter = _build_numeric_choices(float(count), distractors, spec.seed)
        return AnswerResult(AnswerType.MULTIPLE_CHOICE, letter, None, choices, rationale, plan)
    return AnswerResult(AnswerType.NUMERIC, count, 0.0, [], rationale, plan)
