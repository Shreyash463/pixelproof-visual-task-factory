"""Environment loading and path configuration for PixelProof."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ENV_CANDIDATE_FILENAMES: tuple[str, ...] = (".env", ".env.txt", ".env.txt.txt")


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and ((value[0] == '"' and value[-1] == '"') or (value[0] == "'" and value[-1] == "'")):
        return value[1:-1]
    return value


def find_env_file(root: Path | None = None) -> Path | None:
    """Return the first existing env file among .env, .env.txt, .env.txt.txt."""
    base = root or Path.cwd()
    for name in ENV_CANDIDATE_FILENAMES:
        candidate = base / name
        if candidate.is_file():
            return candidate
    return None


def load_env_files(root: Path | None = None, override: bool = False) -> Path | None:
    """Load key=value pairs from .env, .env.txt, or .env.txt.txt if present."""
    env_path = find_env_file(root)
    if env_path is None:
        return None
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        val = _strip_quotes(val)
        if override or key not in os.environ or not os.environ[key]:
            os.environ[key] = val
    return env_path


@dataclass(frozen=True)
class AppConfig:
    """Resolved runtime paths and environment settings."""

    project_root: Path
    data_dir: Path
    tasks_dir: Path
    images_dir: Path
    results_dir: Path
    exports_dir: Path
    docs_dir: Path
    frontend_dist_dir: Path
    gemini_api_key: str | None = field(repr=False)
    eval_models_override: tuple[str, ...]
    live_eval_daily_cap: int
    allowed_origins: tuple[str, ...]
    rpm_limit: int

    @property
    def tasks_jsonl_path(self) -> Path:
        return self.tasks_dir / "tasks.jsonl"

    @property
    def validation_report_path(self) -> Path:
        return self.exports_dir / "validation_report.json"

    @property
    def summary_json_path(self) -> Path:
        return self.results_dir / "summary.json"

    @property
    def results_md_path(self) -> Path:
        return self.docs_dir / "RESULTS.md"


def get_config(project_root: Path | None = None) -> AppConfig:
    """Build AppConfig, loading environment variables from supported env files."""
    root = (project_root or Path(__file__).resolve().parent.parent).resolve()
    load_env_files(root)

    data_dir = root / "data"
    eval_models_raw = os.environ.get("EVAL_MODELS", "").strip()
    eval_models = tuple(m.strip() for m in eval_models_raw.split(",") if m.strip())

    origins_raw = os.environ.get(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    )
    allowed_origins = tuple(o.strip() for o in origins_raw.split(",") if o.strip())

    try:
        daily_cap = int(os.environ.get("LIVE_EVAL_DAILY_CAP", "30"))
    except ValueError:
        daily_cap = 30

    try:
        rpm_limit = int(os.environ.get("EVAL_RPM_LIMIT", "12"))
    except ValueError:
        rpm_limit = 12

    api_key = os.environ.get("GEMINI_API_KEY", "").strip() or None
    if api_key == "your_gemini_api_key_here":
        api_key = None

    return AppConfig(
        project_root=root,
        data_dir=data_dir,
        tasks_dir=data_dir / "tasks",
        images_dir=data_dir / "images",
        results_dir=data_dir / "results",
        exports_dir=data_dir / "exports",
        docs_dir=root / "docs",
        frontend_dist_dir=root / "frontend" / "dist",
        gemini_api_key=api_key,
        eval_models_override=eval_models,
        live_eval_daily_cap=max(1, daily_cap),
        allowed_origins=allowed_origins,
        rpm_limit=max(1, rpm_limit),
    )
