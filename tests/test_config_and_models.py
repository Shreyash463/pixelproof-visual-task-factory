"""Tests for environment loading (.env, .env.txt, .env.txt.txt) and CLI basics."""

from __future__ import annotations

from pathlib import Path

from pixelproof.cli import main
from pixelproof.config import find_env_file, get_config, load_env_files


def test_env_loader_supports_triple_extension(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    env_file = tmp_path / ".env.txt.txt"
    env_file.write_text('GEMINI_API_KEY="test-key-value-123"\nLIVE_EVAL_DAILY_CAP=15\n', encoding="utf-8")

    found = find_env_file(tmp_path)
    assert found == env_file
    loaded = load_env_files(tmp_path, override=True)
    assert loaded == env_file

    cfg = get_config(tmp_path)
    assert cfg.gemini_api_key == "test-key-value-123"
    assert cfg.live_eval_daily_cap == 15
    assert "test-key-value-123" not in repr(cfg)


def test_env_loader_prefers_dot_env_over_txt(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    (tmp_path / ".env").write_text("GEMINI_API_KEY=primary_dot_env\n", encoding="utf-8")
    (tmp_path / ".env.txt.txt").write_text("GEMINI_API_KEY=fallback_txt\n", encoding="utf-8")

    cfg = get_config(tmp_path)
    assert cfg.gemini_api_key == "primary_dot_env"


def test_cli_all_offline_mock(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr("pixelproof.cli.get_config", lambda: get_config(tmp_path))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    rc = main(["all", "--count", "8", "--mock", "--secondary-limit", "4"])
    assert rc == 0
    assert (tmp_path / "data" / "tasks" / "tasks.jsonl").is_file()
    assert (tmp_path / "data" / "exports" / "validation_report.json").is_file()
    assert (tmp_path / "data" / "results" / "summary.json").is_file()
    assert (tmp_path / "docs" / "RESULTS.md").is_file()
