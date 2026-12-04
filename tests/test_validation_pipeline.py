"""Tests for pixel reader accuracy, margin/uniqueness checks, and full validation pipeline."""

from __future__ import annotations

from pixelproof.constants import MAX_PIXEL_ERROR_RATIO, ChartType, Difficulty, QuestionType
from pixelproof.generator.renderers.base import render_chart_to_bytes
from pixelproof.generator.specs import generate_chart_spec
from pixelproof.validation.pipeline import build_and_verify_single_task, validate_existing_dataset
from pixelproof.validation.render_fidelity import verify_render_fidelity


def test_pixel_reader_across_all_chart_types() -> None:
    for idx, ct in enumerate(ChartType):
        qt = QuestionType.SHARE_OF_TOTAL if ct == ChartType.PIE_DONUT else QuestionType.VALUE_LOOKUP
        passed_check = None
        for attempt in range(5):
            spec = generate_chart_spec(88000 + idx * 97 + attempt * 1009, ct, qt, Difficulty.MEDIUM)
            png = render_chart_to_bytes(spec)
            check, rec_spec, tier = verify_render_fidelity(spec, png)
            if check.passed:
                passed_check = (check, rec_spec, tier, spec)
                break
        assert passed_check is not None, f"{ct} failed pixel fidelity after retries"
        check, rec_spec, tier, spec = passed_check
        assert tier == "pixel-verified"
        assert check.metrics["max_error_ratio"] <= MAX_PIXEL_ERROR_RATIO
        assert len(rec_spec.series) == len(spec.series)


def test_build_and_verify_single_task_and_disk_revalidation(small_dataset) -> None:
    cfg, tasks, report = small_dataset
    assert len(tasks) == 12
    assert report.total_accepted == 12
    assert report.pass_rates_by_check["render_fidelity"] == 1.0
    assert report.pass_rates_by_check["all_deterministic"] == 1.0

    reval = validate_existing_dataset(cfg)
    assert reval.total_accepted == 12
    assert reval.pass_rates_by_check["answer_recomputed"] == 1.0

    # Smoke single task construction
    task, png = build_and_verify_single_task(90909, ChartType.BAR, QuestionType.ARGMAX_ARGMIN, Difficulty.EASY)
    assert task.task_id == f"pp_{90909:08x}"
    assert len(png) > 2000


def test_name_color_consistency_and_hard_split(small_dataset) -> None:
    from pixelproof.constants import ChallengeType
    from pixelproof.validation.name_color import (
        check_name_color_consistency,
        find_color_word_conflicts,
    )
    from pixelproof.validation.pipeline import generate_hard_split

    cfg, _, _ = small_dataset
    spec = generate_chart_spec(91919, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.EASY)
    ok_chk = check_name_color_consistency(spec)
    assert ok_chk.passed
    assert find_color_word_conflicts(spec) == []

    bad_cat_spec = spec.model_copy(update={"categories": ["Yellow Line", "Blue Corridor", "Line 3"]})
    bad_chk = check_name_color_consistency(bad_cat_spec)
    assert not bad_chk.passed
    assert "yellow" in bad_chk.detail.lower()

    # Non-color neutral names with partial substrings should not false-trigger
    safe_spec = spec.model_copy(update={"categories": ["Greenwich", "Line 1", "Redlands Terminal"]})
    # Note: 'greenwich' has no word boundary after green, 'redlands' has no boundary after red
    assert find_color_word_conflicts(safe_spec) == []

    # Generate small hard split inside tmp_app_config
    hard_tasks, report = generate_hard_split(cfg, master_seed=777111, target_count=6)
    assert len(hard_tasks) == 6
    assert report.total_accepted == 18
    assert report.pass_rates_by_check["name_color_consistency"] == 1.0
    assert report.pass_rates_by_check["all_deterministic"] == 1.0
    for ht in hard_tasks:
        assert ht.split == "hard"
        assert ChallengeType.NO_DATA_LABELS in ht.visual_challenges
        assert len(ht.visual_challenges) >= 2
