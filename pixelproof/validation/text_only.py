"""Text-only control analysis helpers."""

from __future__ import annotations

from pixelproof.constants import AnswerType
from pixelproof.models import ModelPredictionRecord, Task


def expected_chance_baseline(tasks: list[Task]) -> dict[str, float]:
    """Compute random-guessing baseline accuracy across answer types for honest reporting."""
    if not tasks:
        return {"overall_chance": 0.0, "mc_count": 0, "boolean_count": 0, "open_count": 0}
    chance_sum = 0.0
    mc_count = 0
    bool_count = 0
    open_count = 0
    for t in tasks:
        if t.answer_type == AnswerType.MULTIPLE_CHOICE:
            chance_sum += 0.25
            mc_count += 1
        elif t.answer_type == AnswerType.BOOLEAN:
            chance_sum += 0.50
            bool_count += 1
        else:
            open_count += 1
    return {
        "overall_chance": round(chance_sum / len(tasks), 4),
        "mc_count": mc_count,
        "boolean_count": bool_count,
        "open_count": open_count,
    }


def identify_image_required_core(
    tasks: list[Task],
    text_only_records: dict[str, ModelPredictionRecord],
) -> list[str]:
    """Return task_ids of tasks NOT solved in the text-only control."""
    core_ids: list[str] = []
    for t in tasks:
        rec = text_only_records.get(t.task_id)
        if rec is None or not rec.is_correct:
            core_ids.append(t.task_id)
    return core_ids
