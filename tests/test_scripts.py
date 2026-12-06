"""Tests for URL placeholder patching script and raw reason extraction."""

from __future__ import annotations

from pathlib import Path

from pixelproof.evaluation.stats import extract_answer_and_reason
from pixelproof.models import ChoiceOption
from scripts.set_urls import patch_urls


def test_patch_urls_replaces_placeholders(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir(parents=True, exist_ok=True)
    for rel in ("README.md", "SUBMISSION.md", "docs/DEMO_SCRIPT.md", "docs/REPORT.md"):
        (tmp_path / rel).write_text(
            "Live: PASTE_LIVE_URL_HERE\nVideo: PASTE_VIDEO_URL_HERE\n",
            encoding="utf-8",
        )

    res = patch_urls("https://pixelproof.example.com", "PASTE_VIDEO_URL_HERE", root=tmp_path)
    assert res["README.md"] == {"live_replaced": 1, "video_replaced": 0}
    readme_txt = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "https://pixelproof.example.com" in readme_txt
    assert "PASTE_VIDEO_URL_HERE" in readme_txt


def test_extract_answer_and_reason_handles_long_raw_json() -> None:
    raw_blob = '{"answer": "Uttar Pradesh", "brief_reason": "Wait, let\'s re-read carefully: Punjab is 4000 and Haryana is third."}'
    ans_text, reason = extract_answer_and_reason(raw_blob, raw_blob, [])
    assert ans_text == "Uttar Pradesh"
    assert reason.startswith("Wait, let's re-read")

    choices = [ChoiceOption(label="A", text="62"), ChoiceOption(label="D", text="87")]
    ans_mc, reason_mc = extract_answer_and_reason("D", '{"answer": "D", "brief_reason": "Read D."}', choices)
    assert ans_mc == "D (87)"
    assert reason_mc == "Read D."
