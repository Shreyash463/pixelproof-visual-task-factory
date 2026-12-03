"""In-memory index, ephemeral live-generated task cache, and prediction lookup."""

from __future__ import annotations

import json
from collections import OrderedDict
from dataclasses import dataclass, field

from pixelproof.api.security import LiveEvalQuotaTracker
from pixelproof.config import AppConfig
from pixelproof.constants import MAX_EPHEMERAL_CACHE_SIZE
from pixelproof.evaluation.runner import load_existing_records
from pixelproof.models import ModelPredictionRecord, Task
from pixelproof.validation.pipeline import load_tasks_from_disk


@dataclass
class AppState:
    """In-memory dataset and results index loaded once at FastAPI startup."""

    config: AppConfig
    tasks: list[Task] = field(default_factory=list)
    task_map: dict[str, Task] = field(default_factory=dict)
    predictions_by_task: dict[str, list[ModelPredictionRecord]] = field(default_factory=dict)
    summary: dict = field(default_factory=dict)
    ephemeral_tasks: OrderedDict[str, tuple[Task, bytes]] = field(default_factory=OrderedDict)
    quota_tracker: LiveEvalQuotaTracker = field(init=False)

    def __post_init__(self) -> None:
        self.quota_tracker = LiveEvalQuotaTracker(daily_cap=self.config.live_eval_daily_cap)
        self.reload()

    def reload(self) -> None:
        """Load tasks, prediction JSONLs, and summary.json into memory."""
        self.tasks = load_tasks_from_disk(self.config.tasks_jsonl_path)
        self.task_map = {t.task_id: t for t in self.tasks}

        preds: dict[str, list[ModelPredictionRecord]] = {}
        if self.config.results_dir.exists():
            for mf in sorted(self.config.results_dir.glob("*.jsonl")):
                recs = load_existing_records(mf)
                for (_, mode), rec in recs.items():
                    if mode == "image":
                        preds.setdefault(rec.task_id, []).append(rec)
        self.predictions_by_task = preds

        if self.config.summary_json_path.exists():
            self.summary = json.loads(self.config.summary_json_path.read_text(encoding="utf-8"))
        else:
            self.summary = {}

    def put_ephemeral(self, task: Task, png_bytes: bytes) -> None:
        """Store freshly generated live task in capped LRU cache."""
        if task.task_id in self.ephemeral_tasks:
            self.ephemeral_tasks.move_to_end(task.task_id)
        self.ephemeral_tasks[task.task_id] = (task, png_bytes)
        while len(self.ephemeral_tasks) > MAX_EPHEMERAL_CACHE_SIZE:
            self.ephemeral_tasks.popitem(last=False)

    def get_task(self, task_id: str) -> Task | None:
        if task_id in self.task_map:
            return self.task_map[task_id]
        eph = self.ephemeral_tasks.get(task_id)
        return eph[0] if eph else None

    def get_image_bytes(self, task_id: str) -> bytes | None:
        """Resolve image bytes strictly via indexed task_id (path-traversal-proof)."""
        if task_id in self.task_map:
            task = self.task_map[task_id]
            img_path = (self.config.images_dir / task.image_filename).resolve()
            if img_path.parent != self.config.images_dir.resolve() or not img_path.is_file():
                return None
            return img_path.read_bytes()
        eph = self.ephemeral_tasks.get(task_id)
        return eph[1] if eph else None
