"""Health and metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from pixelproof import __version__
from pixelproof.constants import (
    DATASET_VERSION,
    ChallengeType,
    ChartType,
    Difficulty,
    QuestionType,
)

router = APIRouter(prefix="/api", tags=["meta"])


class HealthResponse(BaseModel):
    status: str
    version: str
    dataset_loaded: int


class ModelCoverageItem(BaseModel):
    model: str
    role: str
    coverage: int
    target_coverage: int
    status: str


class MetaResponse(BaseModel):
    dataset_version: str
    generated_at: str | None
    chart_types: list[str]
    question_types: list[str]
    challenges: list[str]
    difficulties: list[str]
    models: list[ModelCoverageItem]
    counts: dict[str, int]
    evaluation_status: str
    live_eval_remaining: int


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    state = request.app.state.pp
    return HealthResponse(
        status="ok",
        version=__version__,
        dataset_loaded=len(state.tasks),
    )


@router.get("/meta", response_model=MetaResponse)
def meta(request: Request) -> MetaResponse:
    state = request.app.state.pp
    summary = state.summary or {}
    models_dict = summary.get("models", {})
    models = [
        ModelCoverageItem(
            model=m_name,
            role=m.get("role", "evaluated"),
            coverage=int(m.get("coverage", 0)),
            target_coverage=int(m.get("target_coverage", len(state.tasks))),
            status=m.get("status", "partial"),
        )
        for m_name, m in models_dict.items()
    ]
    verified_count = sum(1 for t in state.tasks if t.verification.all_deterministic_passed)
    return MetaResponse(
        dataset_version=summary.get("dataset_version", DATASET_VERSION),
        generated_at=summary.get("generated_at_utc"),
        chart_types=[ct.value for ct in ChartType],
        question_types=[qt.value for qt in QuestionType],
        challenges=[ch.value for ch in ChallengeType],
        difficulties=[d.value for d in Difficulty],
        models=models,
        counts={
            "tasks": len(state.tasks),
            "standard_tasks": sum(1 for t in state.tasks if t.split == "standard"),
            "hard_tasks": sum(1 for t in state.tasks if t.split == "hard"),
            "verified_tasks": verified_count,
            "verified_checks_total": len(state.tasks) * 5,
            "models_evaluated": len(models),
        },
        evaluation_status=summary.get(
            "evaluation_status",
            "evaluation_pending_key" if not state.config.gemini_api_key else "not_evaluated",
        ),
        live_eval_remaining=state.quota_tracker.remaining_daily(),
    )
