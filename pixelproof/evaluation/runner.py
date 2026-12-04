"""Resumable, idempotent append-only JSONL model evaluation runner."""

from __future__ import annotations

import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path

from pixelproof.config import AppConfig, get_config
from pixelproof.constants import (
    DEFAULT_SECONDARY_SUBSET_SIZE,
    PROMPT_VERSION,
    ChartType,
)
from pixelproof.evaluation.adapters.base import ModelAdapter
from pixelproof.evaluation.adapters.gemini import GeminiAdapter, discover_models
from pixelproof.evaluation.adapters.mock import MockAdapter
from pixelproof.evaluation.prompts import build_evaluation_prompt
from pixelproof.evaluation.scoring import parse_and_score
from pixelproof.models import ModelPredictionRecord, Task, VerificationCheckResult
from pixelproof.validation.pipeline import load_tasks_from_disk


def safe_model_filename(model_name: str) -> str:
    """Sanitize model ID into a safe JSONL filename stem."""
    return re.sub(r"[^a-zA-Z0-9._-]+", "_", model_name.removeprefix("models/"))


def load_existing_records(jsonl_path: Path) -> dict[tuple[str, str], ModelPredictionRecord]:
    """Load already-evaluated (task_id, mode) records from an append-only JSONL file."""
    existing: dict[tuple[str, str], ModelPredictionRecord] = {}
    if not jsonl_path.exists():
        return existing
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rec = ModelPredictionRecord.model_validate(json.loads(line))
        # Do not skip records that failed due to transient/quota error or were marked stale
        if rec.error is None and not rec.stale:
            existing[(rec.task_id, rec.mode)] = rec
    return existing


def mark_stale_records(results_dir: Path, stale_task_ids: set[str]) -> int:
    """Mark stored prediction records for modified tasks as stale so resume re-evaluates them."""
    if not stale_task_ids or not results_dir.exists():
        return 0
    marked = 0
    for mf in sorted(results_dir.glob("*.jsonl")):
        lines = mf.read_text(encoding="utf-8").splitlines()
        updated_lines: list[str] = []
        changed = False
        for line in lines:
            s = line.strip()
            if not s:
                continue
            rec = ModelPredictionRecord.model_validate(json.loads(s))
            if rec.task_id in stale_task_ids and not rec.stale:
                rec = rec.model_copy(update={"stale": True})
                marked += 1
                changed = True
            updated_lines.append(rec.model_dump_json())
        if changed:
            mf.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")
    return marked


def select_stratified_subset(tasks: list[Task], limit: int = DEFAULT_SECONDARY_SUBSET_SIZE) -> list[Task]:
    """Deterministically select a balanced subset stratified across split, chart type, and difficulty."""
    if len(tasks) <= limit:
        return list(tasks)
    # Interleave standard and hard buckets across all 6 chart types
    buckets: dict[tuple[str, ChartType], list[Task]] = {}
    for sp in ("hard", "standard"):
        for ct in ChartType:
            buckets[(sp, ct)] = [t for t in tasks if t.split == sp and t.chart_type == ct]

    selected: list[Task] = []
    idx = 0
    keys = list(buckets.keys())
    while len(selected) < limit:
        added = False
        for k in keys:
            if idx < len(buckets[k]):
                selected.append(buckets[k][idx])
                added = True
                if len(selected) >= limit:
                    break
        if not added:
            break
        idx += 1
    return selected


def run_model_on_tasks(
    adapter: ModelAdapter,
    tasks: list[Task],
    images_dir: Path,
    results_dir: Path,
    mode: str = "image",
    max_workers: int = 2,
) -> tuple[list[ModelPredictionRecord], bool]:
    """Evaluate an adapter on tasks in 'image' or 'text_only' mode with resumable JSONL persistence.

    Returns (all_records_for_mode, completed_without_quota_stop).
    """
    results_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = results_dir / f"{safe_model_filename(adapter.model_name)}.jsonl"
    existing = load_existing_records(jsonl_path)
    pending = [t for t in tasks if (t.task_id, mode) not in existing]
    if not pending:
        final_records = [
            rec
            for (tid, m), rec in existing.items()
            if m == mode and tid in {t.task_id for t in tasks}
        ]
        return final_records, True

    completed_cleanly = True
    stop_event = threading.Event()
    write_lock = threading.Lock()
    done_count = len(tasks) - len(pending)

    def _evaluate_task(task: Task) -> ModelPredictionRecord | None:
        if stop_event.is_set():
            return None
        img_bytes: bytes | None = None
        if mode == "image":
            img_path = images_dir / task.image_filename
            if not img_path.exists():
                return None
            img_bytes = img_path.read_bytes()

        prompt = build_evaluation_prompt(task, include_image=(mode == "image"))
        raw = adapter.answer(img_bytes, prompt)
        if raw.error:
            if raw.quota_exhausted:
                stop_event.set()
                return None
            return ModelPredictionRecord(
                task_id=task.task_id,
                model=adapter.model_name,
                mode=mode,
                prompt_version=PROMPT_VERSION,
                raw_text=raw.text,
                parsed_answer=None,
                parse_failed=True,
                is_correct=False,
                latency_ms=raw.latency_ms,
                error=raw.error,
                timestamp_utc=datetime.now(UTC).isoformat(),
            )

        outcome = parse_and_score(raw.text, task)
        return ModelPredictionRecord(
            task_id=task.task_id,
            model=adapter.model_name,
            mode=mode,
            prompt_version=PROMPT_VERSION,
            raw_text=raw.text,
            parsed_answer=outcome.parsed_answer,
            parse_failed=outcome.parse_failed,
            is_correct=outcome.is_correct,
            latency_ms=raw.latency_ms,
            error=None,
            timestamp_utc=datetime.now(UTC).isoformat(),
        )

    workers = max(1, min(max_workers, len(pending)))
    with jsonl_path.open("a", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(
        max_workers=workers
    ) as pool:
        futures = [pool.submit(_evaluate_task, t) for t in pending]
        for fut in as_completed(futures):
            rec = fut.result()
            if rec is None:
                continue
            with write_lock:
                f.write(rec.model_dump_json() + "\n")
                f.flush()
                if rec.error is None:
                    existing[(rec.task_id, mode)] = rec
                done_count += 1
                if done_count % 15 == 0 or done_count == len(tasks):
                    print(f"[{adapter.model_name} {mode}] {done_count}/{len(tasks)}", flush=True)

    if stop_event.is_set():
        completed_cleanly = False

    # Return all valid records for this mode
    final_records = [
        rec for (tid, m), rec in load_existing_records(jsonl_path).items()
        if m == mode and tid in {t.task_id for t in tasks}
    ]
    return final_records, completed_cleanly


def attach_text_only_results_to_tasks(
    tasks: list[Task],
    text_only_records: list[ModelPredictionRecord],
    tasks_jsonl_path: Path,
) -> list[Task]:
    """Attach text_only_control verification results back onto Task objects and persist tasks.jsonl."""
    by_id = {r.task_id: r for r in text_only_records}
    updated: list[Task] = []
    for t in tasks:
        rec = by_id.get(t.task_id)
        if rec is None:
            updated.append(t)
            continue
        solved_text_only = rec.is_correct
        ctrl = VerificationCheckResult(
            passed=not solved_text_only,
            detail=(
                f"Text-only control ({rec.model}) answered '{rec.parsed_answer}' -> "
                + ("SOLVED without image (flagged)" if solved_text_only else "failed without image (image required)")
            ),
            metrics={
                "model": rec.model,
                "solved_without_image": solved_text_only,
                "parsed_answer": rec.parsed_answer,
            },
        )
        ver = t.verification.model_copy(update={"text_only_control": ctrl})
        updated.append(t.model_copy(update={"verification": ver}))

    with tasks_jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
        for t in updated:
            f.write(t.model_dump_json() + "\n")
    return updated


def run_evaluation_pipeline(
    cfg: AppConfig | None = None,
    use_mock: bool = False,
    secondary_limit: int = DEFAULT_SECONDARY_SUBSET_SIZE,
    max_tasks: int | None = None,
) -> dict[str, object]:
    """Execute text-only control + primary image eval + secondary subset eval."""
    config = cfg or get_config()
    tasks = load_tasks_from_disk(config.tasks_jsonl_path)
    if max_tasks is not None:
        tasks = tasks[:max_tasks]
    if not tasks:
        raise RuntimeError("No tasks found on disk. Run 'python -m pixelproof generate' first.")

    config.results_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = config.results_dir / "run_metadata.json"

    if not use_mock and not config.gemini_api_key:
        meta = {
            "status": "evaluation_pending_key",
            "prompt_version": PROMPT_VERSION,
            "total_tasks": len(tasks),
            "models": {},
            "timestamp_utc": datetime.now(UTC).isoformat(),
        }
        metadata_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta

    if use_mock:
        primary_name = "mock-flash-lite"
        extra_names = ["mock-flash"]
        primary_adapter: ModelAdapter = MockAdapter(primary_name, accuracy_bias=0.78)
        extra_adapters: list[ModelAdapter] = [MockAdapter("mock-flash", accuracy_bias=0.86)]
    else:
        assert config.gemini_api_key is not None
        if len(config.eval_models_override) >= 2:
            primary_name = config.eval_models_override[0]
            extra_names = list(config.eval_models_override[1:])
        else:
            primary_name, sec_name = discover_models(config.gemini_api_key, config.eval_models_override)
            extra_names = [sec_name]
        primary_adapter = GeminiAdapter(config.gemini_api_key, primary_name, rpm_limit=config.rpm_limit)
        extra_adapters = [
            GeminiAdapter(config.gemini_api_key, m_name, rpm_limit=config.rpm_limit)
            for m_name in extra_names
        ]

    # 1. Text-only control on all tasks using PRIMARY
    text_recs, text_complete = run_model_on_tasks(
        primary_adapter, tasks, config.images_dir, config.results_dir, mode="text_only"
    )
    tasks = attach_text_only_results_to_tasks(tasks, text_recs, config.tasks_jsonl_path)

    # 2. Image evaluation on ALL tasks using PRIMARY
    prim_recs, prim_complete = run_model_on_tasks(
        primary_adapter, tasks, config.images_dir, config.results_dir, mode="image"
    )

    models_meta: dict[str, dict] = {
        primary_name: {
            "role": "primary",
            "image_covered": len(prim_recs),
            "image_target": len(tasks),
            "text_only_covered": len(text_recs),
            "complete": prim_complete and len(prim_recs) == len(tasks),
        }
    }

    # 3. Image evaluation on stratified subset for each additional model
    subset = select_stratified_subset(tasks, limit=secondary_limit)
    all_extras_complete = True
    for idx, extra_adapter in enumerate(extra_adapters):
        ext_recs, ext_complete = run_model_on_tasks(
            extra_adapter, subset, config.images_dir, config.results_dir, mode="image"
        )
        all_extras_complete = all_extras_complete and ext_complete and len(ext_recs) == len(subset)
        models_meta[extra_adapter.model_name] = {
            "role": "secondary" if idx == 0 else f"comparison_{idx + 1}",
            "image_covered": len(ext_recs),
            "image_target": len(subset),
            "text_only_covered": 0,
            "complete": ext_complete and len(ext_recs) == len(subset),
        }

    meta = {
        "status": "complete" if (text_complete and prim_complete and all_extras_complete) else "partial",
        "prompt_version": PROMPT_VERSION,
        "total_tasks": len(tasks),
        "primary_model": primary_name,
        "secondary_model": extra_names[0] if extra_names else None,
        "models": models_meta,
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }
    metadata_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta
