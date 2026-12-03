"""Shared pytest fixtures for PixelProof."""

from __future__ import annotations

from pathlib import Path

import pytest

from pixelproof.config import AppConfig
from pixelproof.validation.pipeline import generate_verified_dataset


@pytest.fixture()
def tmp_app_config(tmp_path: Path) -> AppConfig:
    """Isolated temporary AppConfig with no real API key."""
    data_dir = tmp_path / "data"
    return AppConfig(
        project_root=tmp_path,
        data_dir=data_dir,
        tasks_dir=data_dir / "tasks",
        images_dir=data_dir / "images",
        results_dir=data_dir / "results",
        exports_dir=data_dir / "exports",
        docs_dir=tmp_path / "docs",
        frontend_dist_dir=tmp_path / "frontend" / "dist",
        gemini_api_key=None,
        eval_models_override=(),
        live_eval_daily_cap=5,
        allowed_origins=("http://localhost:5173",),
        rpm_limit=60,
    )


@pytest.fixture()
def small_dataset(tmp_app_config: AppConfig):
    """Generate a deterministic 12-task dataset inside tmp_app_config."""
    tasks, report = generate_verified_dataset(tmp_app_config, master_seed=123456, target_count=12)
    return tmp_app_config, tasks, report
