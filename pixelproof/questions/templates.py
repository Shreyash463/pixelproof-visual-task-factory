"""Natural-language question templates with multiple paraphrases per question type."""

from __future__ import annotations

import random

from pixelproof.constants import AnswerType, ChartType, QuestionType
from pixelproof.models import ChartSpec
from pixelproof.questions.answers import AnswerResult


def _series_phrase(spec: ChartSpec, series_idx: int, stacked_total: bool) -> str:
    if spec.chart_type in (ChartType.BAR, ChartType.PIE_DONUT):
        return ""
    if stacked_total and spec.chart_type == ChartType.STACKED_BAR:
        return "total combined value across all segments"
    return f"'{spec.series[series_idx].name}'"


def format_question_text(
    spec: ChartSpec,
    question_type: QuestionType,
    answer_result: AnswerResult,
) -> str:
    """Generate a natural-language question with phrasing varied deterministically by seed."""
    rng = random.Random(spec.seed ^ 0x1B873593)
    plan = answer_result.plan
    cats = spec.categories
    series_name = spec.series[plan.series_idx].name
    cat_a = cats[plan.cat_idx_a] if cats else ""
    cat_b = cats[plan.cat_idx_b] if cats else ""
    unit_hint = "%" if spec.chart_type == ChartType.PIE_DONUT else spec.units

    if spec.chart_type == ChartType.SCATTER:
        return _format_scatter_question(rng, spec, question_type, answer_result)

    if question_type == QuestionType.VALUE_LOOKUP:
        if len(spec.series) > 1:
            templates = [
                f"In the chart '{spec.title}', what is the {spec.y_label} value for {cat_a} in the {series_name} series (in {unit_hint})?",
                f"Read the plotted value of {series_name} for {cat_a} (report in {unit_hint}).",
                f"What value does {series_name} reach at {cat_a} ({unit_hint})?",
            ]
        else:
            templates = [
                f"What is the plotted value for {cat_a} in {unit_hint}?",
                f"According to the chart, what value is shown for {cat_a} ({unit_hint})?",
                f"Read the value corresponding to {cat_a} in {unit_hint}.",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.SHARE_OF_TOTAL:
        templates = [
            f"What percentage share of the total does '{cat_a}' represent?",
            f"Looking at the slice proportions, what percent of the whole belongs to {cat_a}?",
            f"Estimate the share of total (%) for {cat_a}.",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.COMPARISON:
        scope = "overall total across segments" if plan.stacked_total_mode else (
            f"for {series_name}" if len(spec.series) > 1 else ""
        )
        scope_str = f" {scope}" if scope else ""
        if answer_result.answer_type == AnswerType.BOOLEAN:
            templates = [
                f"Is {cat_a} strictly higher than {cat_b}{scope_str}?",
                f"Does {cat_a} exceed {cat_b}{scope_str}?",
                f"True or false: {cat_a} has a larger value than {cat_b}{scope_str}.",
            ]
        else:
            templates = [
                f"Which category is higher{scope_str}: {cat_a} or {cat_b}?",
                f"Between {cat_a} and {cat_b}, which shows the larger value{scope_str}?",
                f"Compare {cat_a} and {cat_b}{scope_str} — which one is greater?",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.ARGMAX_ARGMIN:
        extreme = "highest" if plan.find_max else "lowest"
        scope = "total bar height across all segments" if plan.stacked_total_mode else (
            f"in {series_name}" if len(spec.series) > 1 else ""
        )
        scope_str = f" {scope}" if scope else ""
        templates = [
            f"Which category has the {extreme} value{scope_str}?",
            f"Identify the category showing the {extreme} level{scope_str}.",
            f"From the plotted chart, which entry ranks {extreme}{scope_str}?",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.RANK_K:
        ordinal = {2: "second", 3: "third"}.get(plan.rank_k, f"{plan.rank_k}th")
        scope = "by total combined bar height" if plan.stacked_total_mode else (
            f"within {series_name}" if len(spec.series) > 1 else ""
        )
        scope_str = f" {scope}" if scope else ""
        templates = [
            f"Which category has the {ordinal} highest value{scope_str}?",
            f"If you rank all categories from highest to lowest{scope_str}, which one is {ordinal}?",
            f"Identify the {ordinal}-largest category{scope_str}.",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.DIFFERENCE:
        scope = "total across segments" if plan.stacked_total_mode else (
            f"in {series_name}" if len(spec.series) > 1 else ""
        )
        scope_str = f" {scope}" if scope else ""
        templates = [
            f"What is the absolute difference between {cat_a} and {cat_b}{scope_str} (in {unit_hint})?",
            f"By how many {unit_hint} do {cat_a} and {cat_b} differ{scope_str}?",
            f"Compute |{cat_a} - {cat_b}|{scope_str} in {unit_hint}.",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.RATIO_OR_PERCENT_CHANGE:
        idx_start = min(plan.cat_idx_a, plan.cat_idx_b)
        idx_end = max(plan.cat_idx_a, plan.cat_idx_b)
        if idx_start == idx_end:
            idx_end = (idx_start + 1) % len(cats)
        c1, c2 = cats[idx_start], cats[idx_end]
        scope = f" for {series_name}" if len(spec.series) > 1 else ""
        templates = [
            f"What is the percentage change from {c1} to {c2}{scope}?",
            f"By what percent did the value change between {c1} and {c2}{scope}?",
            f"Calculate the percentage change going from {c1} to {c2}{scope}.",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.SUM_OR_TOTAL:
        if spec.chart_type == ChartType.STACKED_BAR:
            templates = [
                f"What is the combined total for {cat_a} across all stacked segments (in {unit_hint})?",
                f"Sum all segments for {cat_a} to find its total value in {unit_hint}.",
            ]
        else:
            scope = f" in {series_name}" if len(spec.series) > 1 else ""
            templates = [
                f"What is the sum of {cat_a} and {cat_b}{scope} (in {unit_hint})?",
                f"Add the values of {cat_a} and {cat_b}{scope} (report in {unit_hint}).",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.TREND_DIRECTION:
        scope = f" for {series_name}" if len(spec.series) > 1 else ""
        templates = [
            f"Which description best matches the overall trend{scope} from {cats[0]} to {cats[-1]}?",
            f"Looking strictly at the plotted data{scope} across all periods, how does the series move?",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS:
        scope = f" in {series_name}" if len(spec.series) > 1 else ""
        templates = [
            f"Between which two consecutive periods does the largest magnitude change occur{scope}?",
            f"Identify the adjacent period transition (e.g., '{cats[0]} to {cats[1]}') with the biggest jump or drop{scope}.",
        ]
        return rng.choice(templates)

    # COUNT_ABOVE_THRESHOLD
    thresh = plan.threshold
    thresh_disp = int(thresh) if abs(thresh - round(thresh)) < 1e-6 else round(thresh, 2)
    scope = "total bar heights" if plan.stacked_total_mode else (
        f"values in {series_name}" if len(spec.series) > 1 else "plotted bars"
    )
    templates = [
        f"How many categories have {scope} strictly greater than {thresh_disp} {unit_hint}?",
        f"Count how many categories exceed the threshold of {thresh_disp} {unit_hint} ({scope}).",
    ]
    return rng.choice(templates)


def _format_scatter_question(
    rng: random.Random,
    spec: ChartSpec,
    question_type: QuestionType,
    answer_result: AnswerResult,
) -> str:
    plan = answer_result.plan
    series_name = spec.series[plan.series_idx].name
    other_name = spec.series[plan.other_series_idx].name
    if question_type == QuestionType.VALUE_LOOKUP:
        kind = "maximum" if plan.find_max else "minimum"
        return rng.choice([
            f"In the scatter plot, what is the {kind} {spec.y_label} value among points in {series_name}?",
            f"Find the {kind} y-axis value plotted for {series_name} (in {spec.units}).",
        ])
    if question_type == QuestionType.COMPARISON:
        if answer_result.answer_type == AnswerType.BOOLEAN:
            return f"Does {series_name} reach a higher maximum {spec.y_label} than {other_name}?"
        return f"Between {series_name} and {other_name}, which series reaches a higher maximum {spec.y_label}?"
    if question_type == QuestionType.ARGMAX_ARGMIN:
        kind = "highest" if plan.find_max else "lowest"
        return f"Which series contains the single point with the {kind} {spec.y_label}?"
    if question_type == QuestionType.DIFFERENCE:
        return f"What is the vertical spread (maximum minus minimum {spec.y_label}) within {series_name} (in {spec.units})?"
    if question_type == QuestionType.SUM_OR_TOTAL:
        return "How many total data points are plotted across all series in the scatter chart?"
    if question_type == QuestionType.COUNT_ABOVE_THRESHOLD:
        thresh = int(plan.threshold) if abs(plan.threshold - round(plan.threshold)) < 1e-6 else round(plan.threshold, 2)
        return f"How many points in {series_name} have a {spec.y_label} strictly greater than {thresh} {spec.units}?"
    return f"What is the overall correlation direction between {spec.x_label} and {spec.y_label} for {series_name}?"


def build_alt_text(spec: ChartSpec) -> str:
    """Generate accessible alt text from the ChartSpec."""
    ct_label = spec.chart_type.value.replace("_", " ")
    if spec.chart_type == ChartType.PIE_DONUT:
        ct_label = "donut chart" if spec.render_options.is_donut else "pie chart"
        return f"{ct_label.capitalize()} of {spec.title}, showing {len(spec.categories)} categories."
    if spec.chart_type == ChartType.SCATTER:
        total_pts = sum(len(s.values) for s in spec.series)
        return f"Scatter chart of {spec.title}, {len(spec.series)} series with {total_pts} plotted points."
    return (
        f"{ct_label.capitalize()} chart of {spec.title}, "
        f"{len(spec.categories)} categories and {len(spec.series)} series in {spec.units}."
    )
