"""Task listing, detail inspection, and path-traversal-proof image serving."""

from __future__ import annotations

import hashlib

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import BaseModel

from pixelproof.constants import ChallengeType, ChartType, Difficulty, QuestionType
from pixelproof.models import ModelPredictionRecord, Task, TaskSummary

router = APIRouter(prefix="/api", tags=["tasks"])


class TaskListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[TaskSummary]


class TaskDetailResponse(BaseModel):
    task: Task
    image_url: str
    model_results: list[ModelPredictionRecord]


def _to_summary(task: Task) -> TaskSummary:
    return TaskSummary(
        task_id=task.task_id,
        split=task.split,
        chart_type=task.chart_type,
        question_type=task.question_type,
        answer_type=task.answer_type,
        difficulty=task.difficulty,
        visual_challenges=task.visual_challenges,
        question=task.question,
        title=task.spec.title,
        domain=task.spec.domain,
        units=task.spec.units,
        image_url=f"/api/tasks/{task.task_id}/image",
        verification_tier=task.verification.verification_tier,
        max_pixel_error_ratio=task.verification.max_pixel_error_ratio,
        all_deterministic_passed=task.verification.all_deterministic_passed,
    )


@router.get("/tasks", response_model=TaskListResponse)
def list_tasks(
    request: Request,
    split: str | None = Query(default=None, pattern=r"^(standard|hard)$"),
    chart_type: ChartType | None = None,
    question_type: QuestionType | None = None,
    difficulty: Difficulty | None = None,
    challenge: ChallengeType | None = None,
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=24, ge=1, le=120),
    offset: int = Query(default=0, ge=0),
) -> TaskListResponse:
    state = request.app.state.pp
    filtered = state.tasks
    if split is not None:
        filtered = [t for t in filtered if t.split == split]
    if chart_type is not None:
        filtered = [t for t in filtered if t.chart_type == chart_type]
    if question_type is not None:
        filtered = [t for t in filtered if t.question_type == question_type]
    if difficulty is not None:
        filtered = [t for t in filtered if t.difficulty == difficulty]
    if challenge is not None:
        filtered = [t for t in filtered if challenge in t.visual_challenges]
    if q:
        needle = q.strip().lower()
        filtered = [
            t
            for t in filtered
            if needle in t.question.lower()
            or needle in t.spec.title.lower()
            or needle in t.spec.domain.lower()
            or needle in t.task_id.lower()
        ]
    total = len(filtered)
    page = filtered[offset : offset + limit]
    return TaskListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[_to_summary(t) for t in page],
    )


@router.get("/tasks/{task_id}", response_model=TaskDetailResponse)
def get_task(request: Request, task_id: str) -> TaskDetailResponse:
    state = request.app.state.pp
    task = state.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
    return TaskDetailResponse(
        task=task,
        image_url=f"/api/tasks/{task.task_id}/image",
        model_results=state.predictions_by_task.get(task.task_id, []),
    )


@router.get("/tasks/{task_id}/image")
def get_task_image(request: Request, task_id: str) -> Response:
    state = request.app.state.pp
    png_bytes = state.get_image_bytes(task_id)
    if png_bytes is None:
        raise HTTPException(status_code=404, detail=f"Image for task '{task_id}' not found.")

    is_ephemeral = task_id not in state.task_map and task_id in state.ephemeral_tasks
    if is_ephemeral:
        return Response(
            content=png_bytes,
            media_type="image/png",
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Pragma": "no-cache",
            },
        )

    etag = f'"{hashlib.sha256(png_bytes).hexdigest()[:16]}"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=86400",
            "ETag": etag,
        },
    )
