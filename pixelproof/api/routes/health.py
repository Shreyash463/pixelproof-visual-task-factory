"""Health and metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

from pixelproof import __version__
from pixelproof.constants import (
    DATASET_VERSION,
    MIN_TASKS_FOR_COMPARISON,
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
    is_probe: bool = False


class MetaResponse(BaseModel):
    dataset_version: str
    generated_at: str | None
    chart_types: list[str]
    question_types: list[str]
    challenges: list[str]
    difficulties: list[str]
    models: list[ModelCoverageItem]
    counts: dict[str, int]
    comparison_threshold: int = MIN_TASKS_FOR_COMPARISON
    evaluation_status: str
    evaluation_status_detail: str = ""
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
            is_probe=bool(m.get("is_probe", int(m.get("coverage", 0)) < MIN_TASKS_FOR_COMPARISON)),
        )
        for m_name, m in models_dict.items()
    ]
    compared_count = sum(1 for m in models if not m.is_probe)
    probe_count = sum(1 for m in models if m.is_probe)
    verified_count = sum(1 for t in state.tasks if t.verification.all_deterministic_passed)
    eval_status = summary.get(
        "evaluation_status",
        "evaluation_pending_key" if not state.config.gemini_api_key else "not_evaluated",
    )
    eval_detail = summary.get(
        "evaluation_status_detail",
        "No model evaluations recorded yet." if not models else "",
    )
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
            "models_evaluated": compared_count,
            "models_compared": compared_count,
            "probe_runs": probe_count,
        },
        comparison_threshold=int(summary.get("comparison_threshold", MIN_TASKS_FOR_COMPARISON)),
        evaluation_status=eval_status,
        evaluation_status_detail=eval_detail,
        live_eval_remaining=state.quota_tracker.remaining_daily(),
    )
