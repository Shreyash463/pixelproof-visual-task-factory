"""Question applicability matrix and difficulty scoring."""

from __future__ import annotations

from pixelproof.constants import (
    EASY_MAX_COMPLEXITY,
    MEDIUM_MAX_COMPLEXITY,
    QUESTION_REASONING_STEPS,
    ChallengeType,
    ChartType,
    Difficulty,
    QuestionType,
)

CHART_QUESTION_COMPATIBILITY: dict[ChartType, tuple[QuestionType, ...]] = {
    ChartType.BAR: (
        QuestionType.VALUE_LOOKUP,
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.DIFFERENCE,
        QuestionType.RATIO_OR_PERCENT_CHANGE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.TREND_DIRECTION,
        QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS,
        QuestionType.COUNT_ABOVE_THRESHOLD,
    ),
    ChartType.GROUPED_BAR: (
        QuestionType.VALUE_LOOKUP,
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.DIFFERENCE,
        QuestionType.RATIO_OR_PERCENT_CHANGE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.COUNT_ABOVE_THRESHOLD,
    ),
    ChartType.STACKED_BAR: (
        QuestionType.VALUE_LOOKUP,
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.DIFFERENCE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.COUNT_ABOVE_THRESHOLD,
    ),
    ChartType.LINE: (
        QuestionType.VALUE_LOOKUP,
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.DIFFERENCE,
        QuestionType.RATIO_OR_PERCENT_CHANGE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.TREND_DIRECTION,
        QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS,
        QuestionType.COUNT_ABOVE_THRESHOLD,
    ),
    ChartType.PIE_DONUT: (
        QuestionType.VALUE_LOOKUP,
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.RANK_K,
        QuestionType.DIFFERENCE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.SHARE_OF_TOTAL,
    ),
    ChartType.SCATTER: (
        QuestionType.VALUE_LOOKUP,
        QuestionType.COMPARISON,
        QuestionType.ARGMAX_ARGMIN,
        QuestionType.DIFFERENCE,
        QuestionType.SUM_OR_TOTAL,
        QuestionType.TREND_DIRECTION,
        QuestionType.COUNT_ABOVE_THRESHOLD,
    ),
}


def compute_difficulty(
    question_type: QuestionType,
    challenges: list[ChallengeType],
) -> Difficulty:
    """Compute difficulty tier from reasoning steps plus active visual challenges.

    Formula:
        complexity = QUESTION_REASONING_STEPS[question_type] + len(challenges)
        complexity <= 2 -> easy
        3 <= complexity <= 4 -> medium
        complexity >= 5 -> hard
    """
    complexity = QUESTION_REASONING_STEPS[question_type] + len(challenges)
    if complexity <= EASY_MAX_COMPLEXITY:
        return Difficulty.EASY
    if complexity <= MEDIUM_MAX_COMPLEXITY:
        return Difficulty.MEDIUM
    return Difficulty.HARD


def valid_difficulties_for_question(question_type: QuestionType) -> tuple[Difficulty, ...]:
    """Return achievable difficulty tiers for a question type under the complexity formula."""
    steps = QUESTION_REASONING_STEPS[question_type]
    valid: list[Difficulty] = []
    if steps <= EASY_MAX_COMPLEXITY:
        valid.append(Difficulty.EASY)
    if steps <= MEDIUM_MAX_COMPLEXITY:
        valid.append(Difficulty.MEDIUM)
    valid.append(Difficulty.HARD)
    return tuple(valid)


def challenge_count_for_difficulty(
    question_type: QuestionType,
    difficulty: Difficulty,
) -> int:
    """Return a target number of visual challenges matching the requested difficulty."""
    steps = QUESTION_REASONING_STEPS[question_type]
    if difficulty == Difficulty.EASY:
        return max(0, EASY_MAX_COMPLEXITY - steps)
    if difficulty == Difficulty.MEDIUM:
        # Prefer 1 challenge when steps=2 or 3, 0 when steps=4
        return max(0, min(2, MEDIUM_MAX_COMPLEXITY - steps))
    # HARD: complexity >= 5
    return max(1, (MEDIUM_MAX_COMPLEXITY + 1) - steps)
