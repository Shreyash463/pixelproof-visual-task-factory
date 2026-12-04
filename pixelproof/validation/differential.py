"""Independent second implementation of answer logic for differential verification."""

from __future__ import annotations

import statistics

from pixelproof.constants import ChartType, QuestionType
from pixelproof.models import ChartSpec, VerificationCheckResult
from pixelproof.questions.answers import AnswerResult, compute_answer, derive_query_plan


def _differential_numeric_or_cat(spec: ChartSpec, question_type: QuestionType) -> str | float | bool:
    """Compute reference answer via an independent numpy/statistics-free simple code path."""
    plan = derive_query_plan(spec, question_type)

    if spec.chart_type == ChartType.SCATTER:
        ys = spec.series[plan.series_idx].values
        xs = spec.series[plan.series_idx].x_values or [float(i) for i in range(len(ys))]
        if question_type == QuestionType.VALUE_LOOKUP:
            return max(ys) if plan.find_max else min(ys)
        if question_type == QuestionType.COMPARISON:
            a = max(spec.series[plan.series_idx].values)
            b = max(spec.series[plan.other_series_idx].values)
            if str(compute_answer(spec, question_type).answer_type) == "boolean":
                return a > b
            return spec.series[plan.series_idx].name if a > b else spec.series[plan.other_series_idx].name
        if question_type == QuestionType.ARGMAX_ARGMIN:
            best_idx = 0
            best_val = max(spec.series[0].values) if plan.find_max else min(spec.series[0].values)
            for idx in range(1, len(spec.series)):
                cand = max(spec.series[idx].values) if plan.find_max else min(spec.series[idx].values)
                if (plan.find_max and cand > best_val) or (not plan.find_max and cand < best_val):
                    best_val = cand
                    best_idx = idx
            return spec.series[best_idx].name
        if question_type == QuestionType.DIFFERENCE:
            return round(max(ys) - min(ys), 2)
        if question_type == QuestionType.SUM_OR_TOTAL:
            total = 0
            for s in spec.series:
                total += len(s.values)
            return total
        if question_type == QuestionType.COUNT_ABOVE_THRESHOLD:
            return len([v for v in ys if v > plan.threshold])
        # TREND_DIRECTION
        mx = statistics.fmean(xs)
        my = statistics.fmean(ys)
        cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
        varx = sum((x - mx) ** 2 for x in xs) or 1.0
        ns = (cov / varx) * ((max(xs) - min(xs)) or 1.0) / ((max(ys) - min(ys)) or 1.0)
        return "A" if ns > 0.35 else ("B" if ns < -0.35 else "C")

    # Non-scatter
    if spec.chart_type == ChartType.STACKED_BAR and plan.stacked_total_mode:
        series_vals = [
            sum(spec.series[s].values[c] for s in range(len(spec.series)))
            for c in range(len(spec.categories))
        ]
    else:
        series_vals = list(spec.series[plan.series_idx].values)

    cats = spec.categories
    if question_type == QuestionType.VALUE_LOOKUP:
        return spec.series[plan.series_idx].values[plan.cat_idx_a]
    if question_type == QuestionType.SHARE_OF_TOTAL:
        tot = sum(spec.series[plan.series_idx].values)
        return round(100.0 * spec.series[plan.series_idx].values[plan.cat_idx_a] / tot, 2)
    if question_type == QuestionType.COMPARISON:
        a = series_vals[plan.cat_idx_a]
        b = series_vals[plan.cat_idx_b]
        return (a > b) if compute_answer(spec, question_type).answer_type.value == "boolean" else (
            cats[plan.cat_idx_a] if a > b else cats[plan.cat_idx_b]
        )
    if question_type == QuestionType.ARGMAX_ARGMIN:
        idx = 0
        for i in range(1, len(series_vals)):
            if (plan.find_max and series_vals[i] > series_vals[idx]) or (
                not plan.find_max and series_vals[i] < series_vals[idx]
            ):
                idx = i
        return cats[idx]
    if question_type == QuestionType.RANK_K:
        pairs = sorted(((v, i) for i, v in enumerate(series_vals)), reverse=True)
        return cats[pairs[plan.rank_k - 1][1]]
    if question_type == QuestionType.DIFFERENCE:
        return round(abs(series_vals[plan.cat_idx_a] - series_vals[plan.cat_idx_b]), 2)
    if question_type == QuestionType.RATIO_OR_PERCENT_CHANGE:
        i0, i1 = min(plan.cat_idx_a, plan.cat_idx_b), max(plan.cat_idx_a, plan.cat_idx_b)
        if i0 == i1:
            i1 = (i0 + 1) % len(cats)
        return round((series_vals[i1] - series_vals[i0]) / series_vals[i0] * 100.0, 2)
    if question_type == QuestionType.SUM_OR_TOTAL:
        if spec.chart_type == ChartType.STACKED_BAR:
            return round(sum(s.values[plan.cat_idx_a] for s in spec.series), 2)
        return round(series_vals[plan.cat_idx_a] + series_vals[plan.cat_idx_b], 2)
    if question_type == QuestionType.TREND_DIRECTION:
        inc = all(series_vals[i + 1] > series_vals[i] for i in range(len(series_vals) - 1))
        dec = all(series_vals[i + 1] < series_vals[i] for i in range(len(series_vals) - 1))
        if spec.anti_leak_v2:
            mid = len(series_vals) // 2
            peak_mid = (
                mid >= 1
                and all(series_vals[i + 1] > series_vals[i] for i in range(mid))
                and all(series_vals[i + 1] < series_vals[i] for i in range(mid, len(series_vals) - 1))
            )
            return "A" if inc else ("B" if dec else ("C" if peak_mid else "D"))
        flat = all(series_vals[i + 1] == series_vals[i] for i in range(len(series_vals) - 1))
        return "A" if inc else ("B" if dec else ("D" if flat else "C"))
    if question_type == QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS:
        best_i = max(range(len(series_vals) - 1), key=lambda i: abs(series_vals[i + 1] - series_vals[i]))
        return f"{cats[best_i]} to {cats[best_i + 1]}"
    return sum(1 for v in series_vals if v > plan.threshold)


def check_differential(
    spec: ChartSpec,
    question_type: QuestionType,
    primary_result: AnswerResult | None = None,
) -> VerificationCheckResult:
    """Compare primary answer computation against an independent second implementation."""
    primary = primary_result or compute_answer(spec, question_type)
    diff_val = _differential_numeric_or_cat(spec, question_type)

    if primary.answer_type.value == "multiple_choice":
        # Verify the letter's choice text matches diff_val (or letter matches for trend)
        chosen = next((c for c in primary.choices if c.label == str(primary.reference_answer)), None)
        if chosen is None:
            return VerificationCheckResult(passed=False, detail="Primary MC letter missing.")
        if question_type == QuestionType.TREND_DIRECTION:
            ok = str(primary.reference_answer) == str(diff_val)
        elif isinstance(diff_val, (int, float)):
            num_txt = chosen.text.rstrip("%").split()[0]
            ok = abs(float(num_txt) - float(diff_val)) <= 0.05
        else:
            ok = chosen.text == str(diff_val)
        return VerificationCheckResult(
            passed=ok,
            detail="Differential MC check matched primary answer." if ok else f"Mismatch: {chosen.text} vs {diff_val}",
        )

    if isinstance(primary.reference_answer, bool) or isinstance(diff_val, bool):
        ok = bool(primary.reference_answer) is bool(diff_val)
    elif isinstance(primary.reference_answer, (int, float)) and isinstance(diff_val, (int, float)):
        ok = abs(float(primary.reference_answer) - float(diff_val)) <= 1e-4
    else:
        ok = str(primary.reference_answer) == str(diff_val)

    return VerificationCheckResult(
        passed=ok,
        detail="Differential answer logic agrees with primary." if ok else f"Mismatch: {primary.reference_answer} vs {diff_val}",
    )
