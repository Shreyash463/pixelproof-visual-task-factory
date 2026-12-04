"""Evaluation summary and failure gallery endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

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
    model_answer: str | float | bool | None
    reference_answer: str | float | bool
    parse_failed: bool
    rationale: str
    image_url: str


class FailuresResponse(BaseModel):
    total: int
    items: list[FailureItem]


@router.get("/summary")
def get_summary(request: Request) -> dict:
    state = request.app.state.pp
    if state.summary:
        return state.summary
    return {
        "evaluation_status": "evaluation_pending_key"
        if not state.config.gemini_api_key
        else "not_evaluated",
        "dataset": {"total_tasks": len(state.tasks)},
        "models": {},
    }


@router.get("/failures", response_model=FailuresResponse)
def get_failures(
    request: Request,
    model: str | None = Query(default=None, max_length=128),
    split: str | None = Query(default=None, pattern=r"^(standard|hard)$"),
    limit: int = Query(default=24, ge=1, le=100),
) -> FailuresResponse:
    state = request.app.state.pp
    items: list[FailureItem] = []
    for task in state.tasks:
        if split and task.split != split:
            continue
        preds = state.predictions_by_task.get(task.task_id, [])
        for pred in preds:
            if pred.is_correct:
                continue
            if model and pred.model != model:
                continue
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
                    model_answer=pred.parsed_answer,
                    reference_answer=task.reference_answer,
                    parse_failed=pred.parse_failed,
                    rationale=task.rationale,
                    image_url=f"/api/tasks/{task.task_id}/image",
                )
            )
    return FailuresResponse(total=len(items), items=items[:limit])
