"""Evaluation summary and grouped failure gallery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from pixelproof.evaluation.stats import extract_answer_and_reason, format_answer_with_choice
from pixelproof.models import ChoiceOption

router = APIRouter(prefix="/api/results", tags=["results"])


class FailureItem(BaseModel):
    task_id: str
    split: str = "standard"
    model: str
    chart_type: str
    question_type: str
    difficulty: str
    challenges: list[str]
    question: str
    choices: list[ChoiceOption] = Field(default_factory=list)
    model_answer: str | float | bool | None
    model_answer_text: str = "parse_failed"
    brief_reason: str = ""
    reference_answer: str | float | bool
    reference_answer_text: str = ""
    parse_failed: bool
    rationale: str
    image_url: str


class ModelVerdictItem(BaseModel):
    model: str
    model_answer: str | float | bool | None
    model_answer_text: str
    brief_reason: str = ""
    is_correct: bool
    parse_failed: bool


class GroupedFailureItem(BaseModel):
    task_id: str
    split: str = "standard"
    chart_type: str
    question_type: str
    difficulty: str
    challenges: list[str]
    question: str
    choices: list[ChoiceOption] = Field(default_factory=list)
    reference_answer: str | float | bool
    reference_answer_text: str
    failed_models: list[ModelVerdictItem]
    passed_models: list[ModelVerdictItem] = Field(default_factory=list)
    rationale: str
    image_url: str


class FailuresResponse(BaseModel):
    total: int
    items: list[FailureItem]
    grouped_total: int = 0
    grouped_items: list[GroupedFailureItem] = Field(default_factory=list)


@router.get("/summary")
def get_summary(request: Request) -> dict:
    state = request.app.state.pp
    if state.summary:
        return state.summary
    return {
        "evaluation_status": "evaluation_pending_key"
        if not state.config.gemini_api_key
        else "not_evaluated",
        "evaluation_status_detail": "No model evaluations recorded yet.",
        "dataset": {"total_tasks": len(state.tasks)},
        "models": {},
    }


@router.get("/failures", response_model=FailuresResponse)
def get_failures(
    request: Request,
    model: str | None = Query(default=None, max_length=128),
    split: str | None = Query(default=None, pattern=r"^(standard|hard)$"),
    question_type: str | None = Query(default=None, max_length=64),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=24, ge=1, le=100),
) -> FailuresResponse:
    state = request.app.state.pp
    items: list[FailureItem] = []
    grouped: list[GroupedFailureItem] = []

    for task in state.tasks:
        if split and task.split != split:
            continue
        if question_type and task.question_type.value != question_type:
            continue
        preds = state.predictions_by_task.get(task.task_id, [])
        if not preds:
            continue

        ref_text = format_answer_with_choice(task.reference_answer, task.choices)
        failed_models: list[ModelVerdictItem] = []
        passed_models: list[ModelVerdictItem] = []

        for pred in preds:
            ans_text, brief_reason = extract_answer_and_reason(
                pred.parsed_answer, pred.raw_text, task.choices
            )
            verdict = ModelVerdictItem(
                model=pred.model,
                model_answer=pred.parsed_answer,
                model_answer_text=ans_text,
                brief_reason=brief_reason,
                is_correct=pred.is_correct,
                parse_failed=pred.parse_failed,
            )
            if pred.is_correct:
                passed_models.append(verdict)
                continue

            if model and pred.model != model:
                continue

            failed_models.append(verdict)
            items.append(
                FailureItem(
                    task_id=task.task_id,
                    split=task.split,
                    model=pred.model,
                    chart_type=task.chart_type.value,
                    question_type=task.question_type.value,
                    difficulty=task.difficulty.value,
                    challenges=[c.value for c in task.visual_challenges],
                    question=task.question,
                    choices=task.choices,
                    model_answer=pred.parsed_answer,
                    model_answer_text=ans_text,
                    brief_reason=brief_reason,
                    reference_answer=task.reference_answer,
                    reference_answer_text=ref_text,
                    parse_failed=pred.parse_failed,
                    rationale=task.rationale,
                    image_url=f"/api/tasks/{task.task_id}/image",
                )
            )

        if failed_models:
            grouped.append(
                GroupedFailureItem(
                    task_id=task.task_id,
                    split=task.split,
                    chart_type=task.chart_type.value,
                    question_type=task.question_type.value,
                    difficulty=task.difficulty.value,
                    challenges=[c.value for c in task.visual_challenges],
                    question=task.question,
                    choices=task.choices,
                    reference_answer=task.reference_answer,
                    reference_answer_text=ref_text,
                    failed_models=failed_models,
                    passed_models=passed_models,
                    rationale=task.rationale,
                    image_url=f"/api/tasks/{task.task_id}/image",
                )
            )

    return FailuresResponse(
        total=len(items),
        items=items[offset : offset + limit],
        grouped_total=len(grouped),
        grouped_items=grouped[offset : offset + limit],
    )
