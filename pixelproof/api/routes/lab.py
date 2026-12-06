"""Interactive Live Lab endpoints: on-the-fly verified generation and quota-protected evaluation."""

from __future__ import annotations

import hashlib
import random

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from pixelproof.constants import MAX_REGEN_ATTEMPTS, ChartType
from pixelproof.evaluation.adapters.gemini import GeminiAdapter, discover_models
from pixelproof.evaluation.prompts import build_evaluation_prompt
from pixelproof.evaluation.scoring import parse_and_score
from pixelproof.models import (
    EvaluateOneRequest,
    EvaluateOneResponse,
    GenerateTaskRequest,
    Task,
)
from pixelproof.questions.types import CHART_QUESTION_COMPATIBILITY, valid_difficulties_for_question
from pixelproof.validation.pipeline import build_and_verify_single_task

router = APIRouter(prefix="/api", tags=["lab"])


class GenerateTaskResponse(BaseModel):
    task: Task
    spec_hash: str
    image_url: str


@router.post("/generate", response_model=GenerateTaskResponse)
def generate_live_task(request: Request, body: GenerateTaskRequest) -> GenerateTaskResponse:
    state = request.app.state.pp
    seed = body.seed if body.seed is not None else random.randint(10_000, 999_999_999)
    rng = random.Random(seed)

    chart_type = body.chart_type or rng.choice(list(ChartType))
    valid_qts = CHART_QUESTION_COMPATIBILITY[chart_type]
    question_type = body.question_type if body.question_type in valid_qts else rng.choice(valid_qts)
    valid_diffs = valid_difficulties_for_question(question_type)
    difficulty = body.difficulty if body.difficulty in valid_diffs else rng.choice(valid_diffs)

    for attempt in range(MAX_REGEN_ATTEMPTS):
        derived = (seed + attempt * 1000003) & 0x7FFFFFFF
        task, png_bytes = build_and_verify_single_task(
            derived,
            chart_type,
            question_type,
            difficulty,
            anti_leak_v2=True,
            include_rule_hint=True,
        )
        if task.verification.all_deterministic_passed:
            # Derive ephemeral ID from ALL generation parameters + spec_hash to prevent stale browser caching
            param_key = f"{seed}|{chart_type.value}|{question_type.value}|{difficulty.value}|{task.spec_hash}"
            ephemeral_id = f"ep_{hashlib.sha256(param_key.encode('utf-8')).hexdigest()[:12]}"
            ephemeral_task = task.model_copy(
                update={"task_id": ephemeral_id, "image_filename": f"{ephemeral_id}.png"}
            )
            state.put_ephemeral(ephemeral_task, png_bytes)
            return GenerateTaskResponse(
                task=ephemeral_task,
                spec_hash=ephemeral_task.spec_hash,
                image_url=f"/api/tasks/{ephemeral_id}/image?v={ephemeral_task.spec_hash}",
            )

    raise HTTPException(
        status_code=500,
        detail="Could not generate a task passing all verification checks within attempt budget.",
    )


def _find_cached_prediction(state, task_id: str, model: str | None):
    preds = state.predictions_by_task.get(task_id, [])
    if not preds:
        return None
    if model:
        for p in preds:
            if p.model == model:
                return p
    return preds[0]


@router.post("/evaluate-one", response_model=EvaluateOneResponse)
def evaluate_one(request: Request, body: EvaluateOneRequest) -> EvaluateOneResponse:
    state = request.app.state.pp
    task = state.get_task(body.task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task '{body.task_id}' not found.")

    png_bytes = state.get_image_bytes(body.task_id)
    if png_bytes is None:
        raise HTTPException(status_code=404, detail=f"Image for task '{body.task_id}' not found.")

    target_model = body.model
    if not target_model:
        prim, _ = discover_models(state.config.gemini_api_key, state.config.eval_models_override)
        target_model = prim
    requested_model = target_model

    # If no API key is configured, fall back to cached prediction if available
    if not state.config.gemini_api_key:
        cached = _find_cached_prediction(state, task.task_id, body.model)
        if cached is not None:
            return EvaluateOneResponse(
                task_id=task.task_id,
                model=cached.model,
                requested_model=requested_model,
                answered_by_model=cached.model,
                fallback_used=False,
                source="cached",
                raw_text=cached.raw_text,
                parsed_answer=cached.parsed_answer,
                reference_answer=task.reference_answer,
                is_correct=cached.is_correct,
                parse_failed=cached.parse_failed,
                latency_ms=cached.latency_ms,
                remaining_daily_quota=state.quota_tracker.remaining_daily(),
                note="Returned stored evaluation result (no live API key configured).",
            )
        raise HTTPException(
            status_code=503,
            detail="Live evaluation unavailable: GEMINI_API_KEY is not configured.",
        )

    client_ip = request.client.host if request.client else "unknown"
    allowed, err_msg, rem = state.quota_tracker.check_and_consume(client_ip)
    if not allowed:
        cached = _find_cached_prediction(state, task.task_id, target_model)
        if cached is not None:
            return EvaluateOneResponse(
                task_id=task.task_id,
                model=cached.model,
                requested_model=requested_model,
                answered_by_model=cached.model,
                fallback_used=cached.model != requested_model,
                source="cached",
                raw_text=cached.raw_text,
                parsed_answer=cached.parsed_answer,
                reference_answer=task.reference_answer,
                is_correct=cached.is_correct,
                parse_failed=cached.parse_failed,
                latency_ms=cached.latency_ms,
                remaining_daily_quota=rem,
                note=f"{err_msg} Showing stored result instead.",
            )
        raise HTTPException(status_code=429, detail=err_msg)

    adapter = GeminiAdapter(
        api_key=state.config.gemini_api_key,
        model_name=target_model,
        rpm_limit=state.config.rpm_limit,
    )
    prompt = build_evaluation_prompt(task, include_image=True)
    raw = adapter.answer(png_bytes, prompt)
    fallback_used = False
    fallback_note: str | None = None
    if raw.error and (raw.quota_exhausted or "429" in raw.error) and not body.model and target_model != "gemini-3.1-flash-lite":
        fallback_model = "gemini-3.1-flash-lite"
        fb_adapter = GeminiAdapter(
            api_key=state.config.gemini_api_key,
            model_name=fallback_model,
            rpm_limit=state.config.rpm_limit,
        )
        fb_raw = fb_adapter.answer(png_bytes, prompt)
        if not fb_raw.error:
            raw = fb_raw
            target_model = fallback_model
            fallback_used = True
            fallback_note = f"Requested {requested_model}; answered by {fallback_model} because of quota."

    if raw.error:
        cached = _find_cached_prediction(state, task.task_id, target_model)
        if cached is not None:
            return EvaluateOneResponse(
                task_id=task.task_id,
                model=cached.model,
                requested_model=requested_model,
                answered_by_model=cached.model,
                fallback_used=cached.model != requested_model,
                source="cached",
                raw_text=cached.raw_text,
                parsed_answer=cached.parsed_answer,
                reference_answer=task.reference_answer,
                is_correct=cached.is_correct,
                parse_failed=cached.parse_failed,
                latency_ms=cached.latency_ms,
                remaining_daily_quota=rem,
                note="Live Gemini quota/API limit hit; showing stored result.",
            )
        status = 429 if (raw.quota_exhausted or "429" in raw.error) else 502
        raise HTTPException(status_code=status, detail="Live model request could not be completed due to upstream quota or transient error.")

    outcome = parse_and_score(raw.text, task)
    return EvaluateOneResponse(
        task_id=task.task_id,
        model=target_model,
        requested_model=requested_model,
        answered_by_model=target_model,
        fallback_used=fallback_used,
        source="live",
        raw_text=raw.text,
        parsed_answer=outcome.parsed_answer,
        reference_answer=task.reference_answer,
        is_correct=outcome.is_correct,
        parse_failed=outcome.parse_failed,
        latency_ms=raw.latency_ms,
        remaining_daily_quota=rem,
        note=fallback_note,
    )
