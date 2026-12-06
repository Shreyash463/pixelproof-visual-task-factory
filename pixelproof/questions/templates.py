"""Natural-language question templates with unambiguous phrasing per chart and question type."""

from __future__ import annotations

import random

from pixelproof.constants import AnswerType, ChartType, QuestionType
from pixelproof.models import ChartSpec
from pixelproof.questions.answers import AnswerResult


def _entity_noun(spec: ChartSpec) -> str:
    """Infer a natural, grammatical singular noun for the x-axis categories."""
    if spec.categories:
        first = spec.categories[0]
        if first.startswith("Q") and "FY" in first:
            return "quarter"
        if first.startswith("Wk "):
            return "week"
        if first.isdigit() and len(first) == 4:
            return "year"
        if first in ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"):
            return "month"
    xl = spec.x_label.lower()
    for key, noun in (
        ("region", "region"),
        ("ward", "ward"),
        ("source", "power source"),
        ("channel", "channel"),
        ("state", "state"),
        ("city", "city"),
        ("issue", "issue category"),
        ("sector", "sector"),
        ("hub", "hub"),
        ("corridor", "corridor"),
        ("period", "period"),
    ):
        if key in xl:
            return noun
    return "category"


def _plural_entity(entity: str) -> str:
    if entity.endswith("y"):
        return f"{entity[:-1]}ies"
    return f"{entity}s"


def format_question_text(
    spec: ChartSpec,
    question_type: QuestionType,
    answer_result: AnswerResult,
    include_rule_hint: bool = False,
) -> str:
    """Generate an unambiguous natural-language question varied deterministically by seed."""
    rng = random.Random(spec.seed ^ 0x1B873593)
    plan = answer_result.plan
    cats = spec.categories
    series_name = spec.series[plan.series_idx].name
    cat_a = cats[plan.cat_idx_a] if cats else ""
    cat_b = cats[plan.cat_idx_b] if cats else ""
    unit_hint = "%" if spec.chart_type == ChartType.PIE_DONUT else spec.units
    entity = _entity_noun(spec)
    entities = _plural_entity(entity)

    if spec.chart_type == ChartType.SCATTER:
        return _format_scatter_question(
            rng, spec, question_type, answer_result, include_rule_hint=include_rule_hint
        )

    if question_type == QuestionType.VALUE_LOOKUP:
        if len(spec.series) > 1:
            templates = [
                f"In the {series_name} series of '{spec.title}', what is the {spec.y_label} value for {cat_a} (in {unit_hint})?",
                f"Read the plotted {series_name} value at {cat_a} (report in {unit_hint}).",
                f"For {cat_a}, what value does the {series_name} series reach ({unit_hint})?",
            ]
        else:
            templates = [
                f"In '{spec.title}', what is the plotted value for {cat_a} (in {unit_hint})?",
                f"According to the chart, what value is shown for {cat_a} ({unit_hint})?",
                f"Read the plotted value corresponding to {cat_a} in {unit_hint}.",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.SHARE_OF_TOTAL:
        templates = [
            f"What percentage share of the total does {cat_a} represent?",
            f"From the slice proportions in '{spec.title}', what percent of the whole belongs to {cat_a}?",
            f"What is the share of total (%) shown for {cat_a}?",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.COMPARISON:
        if plan.stacked_total_mode:
            scope_str = " in total combined bar height across all segments"
        elif len(spec.series) > 1:
            scope_str = f" in the {series_name} series"
        else:
            scope_str = ""

        if answer_result.answer_type == AnswerType.BOOLEAN:
            templates = [
                f"True or false: does {cat_a} have a strictly higher value than {cat_b}{scope_str}?",
                f"Is {cat_a} strictly greater than {cat_b}{scope_str}?",
                f"Does {cat_a} exceed {cat_b}{scope_str}?",
            ]
        else:
            templates = [
                f"Which {entity} has the higher value{scope_str}: {cat_a} or {cat_b}?",
                f"Between {cat_a} and {cat_b}, which shows the larger value{scope_str}?",
                f"Comparing {cat_a} and {cat_b}{scope_str}, which one is greater?",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.ARGMAX_ARGMIN:
        extreme = "highest" if plan.find_max else "lowest"
        if plan.stacked_total_mode:
            templates = [
                f"Across all stacked segments combined, which {entity} has the {extreme} total bar height?",
                f"Which {entity} reaches the {extreme} combined total across all segments?",
            ]
        elif len(spec.series) > 1:
            templates = [
                f"In the {series_name} series, which {entity} has the {extreme} value?",
                f"For {series_name}, identify the {entity} with the {extreme} plotted value.",
                f"Looking at {series_name} only, which {entity} ranks {extreme}?",
            ]
        else:
            templates = [
                f"Which {entity} has the {extreme} plotted value?",
                f"Identify the {entity} showing the {extreme} value in '{spec.title}'.",
                f"From the plotted chart, which {entity} ranks {extreme}?",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.RANK_K:
        ordinal = {2: "second", 3: "third"}.get(plan.rank_k, f"{plan.rank_k}th")
        if plan.stacked_total_mode:
            templates = [
                f"By total combined bar height across all segments, which {entity} has the {ordinal}-highest total?",
                f"Ranking every {entity} by its combined stacked total, which one is {ordinal}-highest?",
                f"Which {entity} ranks {ordinal}-highest in total combined bar height?",
            ]
        elif len(spec.series) > 1:
            templates = [
                f"In the {series_name} series, which {entity} has the {ordinal}-highest value?",
                f"For {series_name}, which {entity} ranks {ordinal}-highest?",
                f"Within the {series_name} series, identify the {ordinal}-highest {entity}.",
            ]
        else:
            templates = [
                f"Which {entity} has the {ordinal}-highest value?",
                f"Ranking all {entities} from highest to lowest, which one is {ordinal}?",
                f"Identify the {entity} with the {ordinal}-highest value in '{spec.title}'.",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.DIFFERENCE:
        if plan.stacked_total_mode:
            scope_str = " in combined stacked total"
        elif len(spec.series) > 1:
            scope_str = f" in the {series_name} series"
        else:
            scope_str = ""
        templates = [
            f"What is the absolute difference between {cat_a} and {cat_b}{scope_str} (in {unit_hint})?",
            f"By how many {unit_hint} do {cat_a} and {cat_b} differ{scope_str}?",
            f"Calculate |{cat_a} - {cat_b}|{scope_str} in {unit_hint}.",
        ]
        return rng.choice(templates)

    if question_type == QuestionType.RATIO_OR_PERCENT_CHANGE:
        idx_start = min(plan.cat_idx_a, plan.cat_idx_b)
        idx_end = max(plan.cat_idx_a, plan.cat_idx_b)
        if idx_start == idx_end:
            idx_end = (idx_start + 1) % len(cats)
        c1, c2 = cats[idx_start], cats[idx_end]
        if len(spec.series) > 1:
            templates = [
                f"In the {series_name} series, what is the percentage change from {c1} to {c2}?",
                f"For {series_name}, by what percent did the value change from {c1} to {c2}?",
                f"Calculate the percentage change from {c1} to {c2} in {series_name}.",
            ]
        else:
            templates = [
                f"What is the percentage change from {c1} to {c2}?",
                f"By what percent did the plotted value change from {c1} to {c2}?",
                f"Calculate the percentage change going from {c1} to {c2}.",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.SUM_OR_TOTAL:
        if spec.chart_type == ChartType.STACKED_BAR:
            templates = [
                f"What is the combined total for {cat_a} across all stacked segments (in {unit_hint})?",
                f"Sum every stacked segment for {cat_a} to find its total value in {unit_hint}.",
            ]
        elif len(spec.series) > 1:
            templates = [
                f"In the {series_name} series, what is the sum of {cat_a} and {cat_b} (in {unit_hint})?",
                f"Add the values of {cat_a} and {cat_b} for {series_name} (report in {unit_hint}).",
            ]
        else:
            templates = [
                f"What is the sum of {cat_a} and {cat_b} (in {unit_hint})?",
                f"Add the plotted values of {cat_a} and {cat_b} (report in {unit_hint}).",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.TREND_DIRECTION:
        rule_suffix = (
            " (rule: strictly increasing, strictly decreasing, peaks mid-series then declines, or mixed)"
            if include_rule_hint
            else ""
        )
        if len(spec.series) > 1:
            templates = [
                f"In the {series_name} series, which description best matches the overall trend from {cats[0]} to {cats[-1]}{rule_suffix}?",
                f"Looking strictly at {series_name} from {cats[0]} to {cats[-1]}, how does the series move{rule_suffix}?",
            ]
        else:
            templates = [
                f"Which description best matches the overall trend from {cats[0]} to {cats[-1]}{rule_suffix}?",
                f"Looking strictly at the plotted values from {cats[0]} to {cats[-1]}, how does the series move{rule_suffix}?",
            ]
        return rng.choice(templates)

    if question_type == QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS:
        if len(spec.series) > 1:
            templates = [
                f"In the {series_name} series, between which two consecutive {entities} does the largest magnitude change occur?",
                f"For {series_name}, identify the adjacent transition (e.g., '{cats[0]} to {cats[1]}') with the largest absolute change.",
            ]
        else:
            templates = [
                f"Between which two consecutive {entities} does the largest magnitude change occur?",
                f"Identify the adjacent transition (e.g., '{cats[0]} to {cats[1]}') with the largest absolute change.",
            ]
        return rng.choice(templates)

    # COUNT_ABOVE_THRESHOLD
    thresh = plan.threshold
    thresh_disp = int(thresh) if abs(thresh - round(thresh)) < 1e-6 else round(thresh, 2)
    if plan.stacked_total_mode:
        templates = [
            f"How many {entities} have a combined stacked total strictly greater than {thresh_disp} {unit_hint}?",
            f"Count how many {entities} exceed {thresh_disp} {unit_hint} in total stacked bar height.",
        ]
    elif len(spec.series) > 1:
        templates = [
            f"In the {series_name} series, how many {entities} have values strictly greater than {thresh_disp} {unit_hint}?",
            f"For {series_name}, count how many {entities} exceed the threshold of {thresh_disp} {unit_hint}.",
        ]
    else:
        templates = [
            f"How many {entities} have plotted values strictly greater than {thresh_disp} {unit_hint}?",
            f"Count how many {entities} exceed the threshold of {thresh_disp} {unit_hint}.",
        ]
    return rng.choice(templates)


def _format_scatter_question(
    rng: random.Random,
    spec: ChartSpec,
    question_type: QuestionType,
    answer_result: AnswerResult,
    include_rule_hint: bool = False,
) -> str:
    plan = answer_result.plan
    series_name = spec.series[plan.series_idx].name
    other_name = spec.series[plan.other_series_idx].name
    if question_type == QuestionType.VALUE_LOOKUP:
        kind = "maximum" if plan.find_max else "minimum"
        return rng.choice([
            f"In the {series_name} series of the scatter plot, what is the {kind} {spec.y_label} value (in {spec.units})?",
            f"Find the {kind} y-axis value plotted for {series_name} (report in {spec.units}).",
        ])
    if question_type == QuestionType.COMPARISON:
        if answer_result.answer_type == AnswerType.BOOLEAN:
            return f"Does {series_name} reach a strictly higher maximum {spec.y_label} than {other_name}?"
        return f"Between {series_name} and {other_name}, which series reaches a higher maximum {spec.y_label}?"
    if question_type == QuestionType.ARGMAX_ARGMIN:
        kind = "highest" if plan.find_max else "lowest"
        return f"Which series contains the single point with the {kind} {spec.y_label}?"
    if question_type == QuestionType.DIFFERENCE:
        return f"For the {series_name} series, what is the vertical spread (maximum minus minimum {spec.y_label}) in {spec.units}?"
    if question_type == QuestionType.SUM_OR_TOTAL:
        return "How many total data points are plotted across all series in the scatter chart?"
    if question_type == QuestionType.COUNT_ABOVE_THRESHOLD:
        thresh = int(plan.threshold) if abs(plan.threshold - round(plan.threshold)) < 1e-6 else round(plan.threshold, 2)
        return f"In the {series_name} series, how many points have a {spec.y_label} strictly greater than {thresh} {spec.units}?"
    if include_rule_hint:
        return (
            f"In the {series_name} series, what is the overall correlation direction between {spec.x_label} "
            f"and {spec.y_label} (Positive if normalized slope > 0.35, Negative if < -0.35, otherwise Mixed)?"
        )
    return f"In the {series_name} series, what is the overall correlation direction between {spec.x_label} and {spec.y_label}?"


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
