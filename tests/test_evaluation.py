"""Tests for scoring, parsing edge cases, rate limiting, resumable runner, and stats."""

from __future__ import annotations

import json

from pixelproof.constants import AnswerType, ChartType, Difficulty, QuestionType
from pixelproof.evaluation.adapters.mock import MockAdapter
from pixelproof.evaluation.ratelimit import (
    TokenBucketLimiter,
    call_with_retry,
    is_daily_quota_error,
    parse_retry_after_seconds,
)
from pixelproof.evaluation.runner import run_evaluation_pipeline, run_model_on_tasks
from pixelproof.evaluation.scoring import parse_and_score
from pixelproof.evaluation.stats import generate_summary_and_report, wilson_ci
from pixelproof.validation.pipeline import build_and_verify_single_task


def test_scoring_parsing_edge_cases() -> None:
    num_task, _ = build_and_verify_single_task(30001, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.EASY)
    # Force a clean numeric task
    num_task = num_task.model_copy(update={"answer_type": AnswerType.NUMERIC, "reference_answer": 120.0, "tolerance": 5.0})

    ok_fenced = parse_and_score('```json\n{"answer": "123.5", "brief_reason": "bar height"}\n```', num_task)
    assert not ok_fenced.parse_failed
    assert ok_fenced.is_correct

    out_of_tol = parse_and_score('{"answer": 135}', num_task)
    assert not out_of_tol.parse_failed
    assert not out_of_tol.is_correct

    bad_parse = parse_and_score("I cannot read the image", num_task)
    assert bad_parse.parse_failed
    assert not bad_parse.is_correct

    bool_task = num_task.model_copy(update={"answer_type": AnswerType.BOOLEAN, "reference_answer": True})
    assert parse_and_score('{"answer": true}', bool_task).is_correct
    assert not parse_and_score("No, false", bool_task).is_correct

    cat_task = num_task.model_copy(update={"answer_type": AnswerType.CATEGORICAL, "reference_answer": "Mumbai Metro"})
    assert parse_and_score('{"answer": "mumbai metro"}', cat_task).is_correct
    assert parse_and_score('The region is Mumbai Metro based on the bars.', cat_task).is_correct
    assert parse_and_score("", cat_task).parse_failed

    # Comma-formatted numeric and embedded JSON fallback
    assert parse_and_score("The value is 1,23.5 INR Cr", num_task).is_correct
    assert parse_and_score('Here is the result: {"answer": 121}', num_task).is_correct

    # Multiple choice text fallback
    from pixelproof.models import ChoiceOption
    mc_task = num_task.model_copy(
        update={
            "answer_type": AnswerType.MULTIPLE_CHOICE,
            "reference_answer": "B",
            "choices": [
                ChoiceOption(label="A", text="100"),
                ChoiceOption(label="B", text="120"),
                ChoiceOption(label="C", text="140"),
                ChoiceOption(label="D", text="160"),
            ],
        }
    )
    assert parse_and_score('{"answer": "120"}', mc_task).parsed_answer == "B"
    assert parse_and_score("Answer: B.", mc_task).is_correct


def test_gemini_discovery_and_adapter_mocked(monkeypatch) -> None:
    from types import SimpleNamespace

    from pixelproof.evaluation.adapters.gemini import GeminiAdapter, discover_models

    fake_models = [
        SimpleNamespace(name="models/gemini-2.5-flash", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-3.1-flash-lite", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-3.5-flash-lite", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-3.8-flash", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-3-pro-image", supported_actions=["generateContent"]),
        SimpleNamespace(name="models/gemini-embedding-2", supported_actions=["embedContent"]),
    ]

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = SimpleNamespace(
                list=lambda: fake_models,
                generate_content=lambda **kw: SimpleNamespace(text='{"answer": "A"}'),
            )

    monkeypatch.setattr("pixelproof.evaluation.adapters.gemini.genai.Client", FakeClient)
    prim, sec = discover_models("fake-key")
    assert prim == "gemini-3.5-flash-lite"
    assert sec == "gemini-3.8-flash"
    assert discover_models("fake-key", override=("custom-a", "custom-b")) == ("custom-a", "custom-b")

    adapter = GeminiAdapter("fake-key", prim, rpm_limit=600)
    resp = adapter.answer(b"png-bytes", "prompt")
    assert resp.text == '{"answer": "A"}'
    assert resp.error is None

    # Quota error path
    class QuotaFailClient:
        def __init__(self, **kwargs):
            def fail(**kw):
                raise RuntimeError("429 GenerateRequestsPerDayPerProjectPerModel exhausted")

            self.models = SimpleNamespace(list=list, generate_content=fail)

    monkeypatch.setattr("pixelproof.evaluation.adapters.gemini.genai.Client", QuotaFailClient)
    q_adapter = GeminiAdapter("fake-key", prim, rpm_limit=600)
    q_resp = q_adapter.answer(None, "prompt")
    assert q_resp.quota_exhausted
    assert q_resp.error is not None


def test_rate_limiter_and_retry_after() -> None:
    sleeps: list[float] = []
    limiter = TokenBucketLimiter(rpm=60)
    limiter.acquire(sleep_fn=sleeps.append)
    limiter.acquire(sleep_fn=sleeps.append)
    assert any(s > 0 for s in sleeps)

    assert parse_retry_after_seconds("429 RESOURCE_EXHAUSTED. Please retry in 14.5s.") == 14.5
    assert is_daily_quota_error("GenerateRequestsPerDayPerProjectPerModel exceeded")
    assert not is_daily_quota_error("Rate limit PerMinute exceeded")

    attempts = {"n": 0}

    def flaky() -> str:
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise RuntimeError("429 Too Many Requests. retry in 1s")
        return "ok"

    res = call_with_retry(flaky, limiter=TokenBucketLimiter(rpm=600), sleep_fn=lambda _: None)
    assert res == "ok"
    assert attempts["n"] == 2


def test_resumable_runner_and_summary(small_dataset) -> None:
    cfg, tasks, _ = small_dataset
    adapter = MockAdapter("mock-test-model")

    # Run first 5 tasks, then resume all 12 -> total JSONL lines must stay 12 (idempotent!)
    recs1, ok1 = run_model_on_tasks(adapter, tasks[:5], cfg.images_dir, cfg.results_dir, mode="image")
    assert ok1 and len(recs1) == 5

    recs2, ok2 = run_model_on_tasks(adapter, tasks, cfg.images_dir, cfg.results_dir, mode="image")
    assert ok2 and len(recs2) == 12

    jsonl_lines = (cfg.results_dir / "mock-test-model.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(jsonl_lines) == 12

    # Full mock pipeline + stats
    meta = run_evaluation_pipeline(cfg, use_mock=True, secondary_limit=6)
    assert meta["status"] == "complete"
    summary = generate_summary_and_report(cfg)
    assert summary["dataset"]["total_tasks"] == 12
    assert "mock-flash-lite" in summary["models"]
    assert "mock-flash" in summary["models"]
    assert (cfg.results_dir / "summary.json").is_file()
    assert (cfg.docs_dir / "RESULTS.md").is_file()

    # Check Wilson CI bounds
    lo, hi = wilson_ci(8, 10)
    assert 0.4 < lo < 0.8 < hi <= 1.0
    # Verify JSON is valid
    loaded = json.loads(cfg.summary_json_path.read_text(encoding="utf-8"))
    assert loaded["text_only_control"]["covered"] == 12


def test_newcombe_diff_ci_mark_stale_and_disagreements(small_dataset) -> None:
    from pixelproof.evaluation.runner import load_existing_records, mark_stale_records
    from pixelproof.evaluation.stats import newcombe_diff_ci
    from pixelproof.validation.pipeline import generate_hard_split

    cfg, tasks, _ = small_dataset
    # Clear difference -> significant
    diff_sig, lo_s, hi_s, is_sig = newcombe_diff_ci(90, 100, 40, 100)
    assert diff_sig == 50.0
    assert is_sig is True
    assert lo_s > 0 and hi_s > lo_s

    # Small sample overlapping difference -> not significant
    _, lo_n, hi_n, not_sig = newcombe_diff_ci(3, 5, 4, 8)
    assert not_sig is False
    assert lo_n <= 0.0 <= hi_n

    # Generate hard split so summary covers both standard & hard
    generate_hard_split(cfg, master_seed=654321, target_count=6)
    run_evaluation_pipeline(cfg, use_mock=True, secondary_limit=12)
    summary = generate_summary_and_report(cfg)
    assert summary["dataset"]["by_split"] == {"standard": 12, "hard": 6}
    assert isinstance(summary["disagreements"], list)
    assert "standard" in summary["models"]["mock-flash-lite"]["split_breakdowns"]
    assert "hard" in summary["models"]["mock-flash-lite"]["split_breakdowns"]

    # Stale marking hides stale predictions from load_existing_records
    stale_id = tasks[0].task_id
    marked = mark_stale_records(cfg.results_dir, {stale_id})
    assert marked >= 2
    reloaded = load_existing_records(cfg.results_dir / "mock-flash-lite.jsonl")
    assert (stale_id, "image") not in reloaded


def test_paired_comparison_probe_threshold_and_choice_text() -> None:
    from datetime import UTC, datetime

    from pixelproof.constants import MIN_TASKS_FOR_COMPARISON
    from pixelproof.evaluation.stats import (
        compute_paired_comparisons,
        format_answer_with_choice,
        mcnemar_exact_p,
        newcombe_paired_ci,
    )
    from pixelproof.models import ChoiceOption, ModelPredictionRecord

    assert MIN_TASKS_FOR_COMPARISON == 30

    # Worked paired example: n=40, both_right=24, only_a=10, only_b=2, both_wrong=4
    # acc_a = 34/40 = 85.0%, acc_b = 26/40 = 65.0%, diff = +20.0 pp, McNemar b=10 vs c=2
    diff_pp, lo_pp, hi_pp, p_val = newcombe_paired_ci(both_right=24, only_a=10, only_b=2, both_wrong=4)
    assert diff_pp == 20.0
    assert lo_pp > 0.0 and hi_pp > lo_pp
    assert p_val == mcnemar_exact_p(10, 2)
    assert p_val < 0.05

    # Synthetic 36 tasks -> paired comparison included (>=30), 8-task probe excluded (<30)
    task_objs = [
        build_and_verify_single_task(41000 + i * 19, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.EASY)[0]
        for i in range(36)
    ]
    task_map = {t.task_id: t for t in task_objs}
    core_ids = set(task_map.keys())
    now = datetime.now(UTC).isoformat()

    def _rec(tid: str, model: str, ok: bool) -> ModelPredictionRecord:
        return ModelPredictionRecord(
            task_id=tid, model=model, mode="image", prompt_version="v1.0",
            raw_text="{}", parsed_answer=10, is_correct=ok, timestamp_utc=now,
        )

    records_by_model = {
        "model-a": [_rec(t.task_id, "model-a", i % 5 != 0) for i, t in enumerate(task_objs)],
        "model-b": [_rec(t.task_id, "model-b", i % 2 == 0) for i, t in enumerate(task_objs)],
        "probe-model": [_rec(t.task_id, "probe-model", True) for t in task_objs[:8]],
    }
    pairs = compute_paired_comparisons(records_by_model, task_map, core_ids)
    assert len(pairs) == 1
    assert pairs[0]["model_a"] == "model-a" and pairs[0]["model_b"] == "model-b"
    assert pairs[0]["image_core_shared"]["n_common"] == 36

    # Choice formatting helper
    choices = [ChoiceOption(label="A", text="62"), ChoiceOption(label="D", text="87")]
    assert format_answer_with_choice("D", choices) == "D (87)"
    assert format_answer_with_choice("a", choices) == "A (62)"
    assert format_answer_with_choice(42, []) == "42"
