"""Tests for FastAPI endpoints, quota protection, security headers, and path traversal safety."""

from __future__ import annotations

import io
import zipfile

from fastapi.testclient import TestClient

from pixelproof.api.app import create_app
from pixelproof.evaluation.runner import run_evaluation_pipeline
from pixelproof.evaluation.stats import generate_summary_and_report


def test_api_endpoints_and_security(small_dataset) -> None:
    cfg, tasks, _ = small_dataset
    run_evaluation_pipeline(cfg, use_mock=True, secondary_limit=6)
    generate_summary_and_report(cfg)

    app = create_app(cfg)
    client = TestClient(app)

    # Health & Meta
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["dataset_loaded"] == 12
    assert r_health.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in r_health.headers["content-security-policy"]

    r_meta = client.get("/api/meta")
    assert r_meta.status_code == 200
    assert r_meta.json()["counts"]["tasks"] == 12

    # Task list + filtering + 422 validation
    r_list = client.get("/api/tasks?limit=5&offset=0")
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 12
    assert len(r_list.json()["items"]) == 5

    assert client.get("/api/tasks?limit=999").status_code == 422

    # Task detail & image + ETag + 404 + path traversal guard
    tid = tasks[0].task_id
    r_detail = client.get(f"/api/tasks/{tid}")
    assert r_detail.status_code == 200
    assert r_detail.json()["task"]["task_id"] == tid

    r_img = client.get(f"/api/tasks/{tid}/image")
    assert r_img.status_code == 200
    assert r_img.headers["content-type"] == "image/png"
    etag = r_img.headers["etag"]
    assert client.get(f"/api/tasks/{tid}/image", headers={"If-None-Match": etag}).status_code == 304

    assert client.get("/api/tasks/nonexistent_id_999").status_code == 404
    assert client.get("/api/tasks/..%2F..%2F.env/image").status_code in (400, 404)

    # Summary & Failures
    r_sum = client.get("/api/results/summary")
    assert r_sum.status_code == 200
    assert "models" in r_sum.json()

    r_fail = client.get("/api/results/failures?limit=10")
    assert r_fail.status_code == 200

    # Live Lab generate + ephemeral image
    r_gen = client.post("/api/generate", json={"seed": 454545, "chart_type": "bar"})
    assert r_gen.status_code == 200
    gen_tid = r_gen.json()["task"]["task_id"]
    assert client.get(f"/api/tasks/{gen_tid}/image").status_code == 200

    # Evaluate-one without live key falls back to cached mock result
    r_eval = client.post("/api/evaluate-one", json={"task_id": tid})
    assert r_eval.status_code == 200
    assert r_eval.json()["source"] == "cached"

    # Evaluate-one invalid task_id pattern -> 422
    assert client.post("/api/evaluate-one", json={"task_id": "../bad"}).status_code == 422

    # Dataset zip download
    r_zip = client.get("/api/dataset/download")
    assert r_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(r_zip.content)) as zf:
        names = zf.namelist()
        assert "tasks/tasks.jsonl" in names
        assert f"images/{tasks[0].image_filename}" in names


def test_api_split_filters(small_dataset) -> None:
    from pixelproof.validation.pipeline import generate_hard_split

    cfg, _, _ = small_dataset
    generate_hard_split(cfg, master_seed=888111, target_count=4)
    run_evaluation_pipeline(cfg, use_mock=True, secondary_limit=8)
    generate_summary_and_report(cfg)

    app = create_app(cfg)
    client = TestClient(app)

    meta = client.get("/api/meta").json()
    assert meta["counts"]["standard_tasks"] == 12
    assert meta["counts"]["hard_tasks"] == 4
    assert meta["counts"]["tasks"] == 16

    hard_list = client.get("/api/tasks?split=hard").json()
    assert hard_list["total"] == 4
    assert all(item["split"] == "hard" for item in hard_list["items"])

    std_list = client.get("/api/tasks?split=standard").json()
    assert std_list["total"] == 12
    assert all(item["split"] == "standard" for item in std_list["items"])

    r_fail_hard = client.get("/api/results/failures?split=hard")
    assert r_fail_hard.status_code == 200
    assert all(item["split"] == "hard" for item in r_fail_hard.json()["items"])


def test_evaluate_one_rate_limit_429(small_dataset, monkeypatch) -> None:
    cfg, tasks, _ = small_dataset
    # Give a dummy key so live path is attempted, and mock GeminiAdapter to avoid network
    from dataclasses import replace

    from pixelproof.evaluation.adapters.base import RawResponse

    live_cfg = replace(cfg, gemini_api_key="dummy-key-for-rate-limit-test", live_eval_daily_cap=2)
    monkeypatch.setattr(
        "pixelproof.api.routes.lab.GeminiAdapter.answer",
        lambda self, img, prompt: RawResponse(text='{"answer": 100}', latency_ms=10.0),
    )
    app = create_app(live_cfg)
    client = TestClient(app)

    tid = tasks[0].task_id
    # 2 allowed (daily cap = 2), 3rd hits 429
    assert client.post("/api/evaluate-one", json={"task_id": tid, "model": "gemini-3.5-flash-lite"}).status_code == 200
    assert client.post("/api/evaluate-one", json={"task_id": tid, "model": "gemini-3.5-flash-lite"}).status_code == 200
    r3 = client.post("/api/evaluate-one", json={"task_id": tid, "model": "gemini-3.5-flash-lite"})
    assert r3.status_code == 429
    assert "quota" in r3.json()["detail"].lower() or "rate limit" in r3.json()["detail"].lower()


def test_grouped_failures_and_live_lab_transparency(small_dataset, monkeypatch) -> None:
    from dataclasses import replace

    from pixelproof.evaluation.adapters.base import RawResponse

    cfg, tasks, _ = small_dataset
    run_evaluation_pipeline(cfg, use_mock=True, secondary_limit=12)
    generate_summary_and_report(cfg)

    # Probe threshold (<30) flags mock models as probe runs cleanly in /api/meta
    app = create_app(cfg)
    client = TestClient(app)
    meta = client.get("/api/meta").json()
    assert meta["comparison_threshold"] == 30
    assert meta["counts"]["probe_runs"] == 2
    assert meta["counts"]["models_compared"] == 0

    # Grouped failures + question_type/offset + MCQ choice text fields
    r_fail = client.get("/api/results/failures?limit=5&offset=0")
    assert r_fail.status_code == 200
    body = r_fail.json()
    assert "grouped_items" in body and "grouped_total" in body
    for grp in body["grouped_items"]:
        assert len(grp["failed_models"]) >= 1
        assert grp["reference_answer_text"]

    # Live Lab fallback transparency (requested X -> answered by Y)
    calls: list[str] = []

    def fake_answer(self, img, prompt):
        calls.append(self.model_name)
        if len(calls) == 1:
            return RawResponse(text="", latency_ms=15.0, error="429 RESOURCE_EXHAUSTED", quota_exhausted=True)
        return RawResponse(text='{"answer": 100}', latency_ms=25.0)

    live_cfg = replace(cfg, gemini_api_key="dummy-key", live_eval_daily_cap=20)
    monkeypatch.setattr("pixelproof.api.routes.lab.discover_models", lambda *a, **kw: ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"))
    monkeypatch.setattr("pixelproof.api.routes.lab.GeminiAdapter.answer", fake_answer)
    live_client = TestClient(create_app(live_cfg))

    gen_tid = live_client.post("/api/generate", json={"seed": 771122, "chart_type": "bar"}).json()["task"]["task_id"]
    r_fb = live_client.post("/api/evaluate-one", json={"task_id": gen_tid})
    assert r_fb.status_code == 200
    res_json = r_fb.json()
    assert res_json["requested_model"] == "gemini-3.5-flash-lite"
    assert res_json["answered_by_model"] == "gemini-3.1-flash-lite"
    assert res_json["fallback_used"] is True
    assert "quota" in res_json["note"].lower()

    # App startup with missing GEMINI_API_KEY starts cleanly & returns friendly 503 for uncached live eval
    no_key_cfg = replace(cfg, gemini_api_key=None)
    nk_client = TestClient(create_app(no_key_cfg))
    assert nk_client.get("/api/health").status_code == 200
    nk_tid = nk_client.post("/api/generate", json={"seed": 771133, "chart_type": "bar"}).json()["task"]["task_id"]
    r_503 = nk_client.post("/api/evaluate-one", json={"task_id": nk_tid})
    assert r_503.status_code == 503
    assert "gemini_api_key" in r_503.json()["detail"].lower()


def test_live_lab_unique_ids_cache_headers_and_rule_hints(small_dataset) -> None:
    import hashlib

    from pixelproof.constants import ChartType, Difficulty, QuestionType
    from pixelproof.generator.specs import generate_chart_spec
    from pixelproof.questions.answers import compute_answer
    from pixelproof.questions.templates import format_question_text

    cfg, tasks, _ = small_dataset
    app = create_app(cfg)
    client = TestClient(app)

    # Same seed across ALL 6 chart types must yield distinct task_ids, spec_hashes, image_urls, and PNG bytes
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    seen_img_digests: set[str] = set()
    for ct in ChartType:
        res = client.post("/api/generate", json={"seed": 202699, "chart_type": ct.value})
        assert res.status_code == 200
        body = res.json()
        tid = body["task"]["task_id"]
        shash = body["spec_hash"]
        img_url = body["image_url"]
        assert tid.startswith("ep_")
        assert f"?v={shash}" in img_url
        assert tid not in seen_ids
        assert shash not in seen_hashes
        seen_ids.add(tid)
        seen_hashes.add(shash)

        r_img = client.get(img_url)
        assert r_img.status_code == 200
        assert "no-store" in r_img.headers["cache-control"].lower()
        img_sha = hashlib.sha256(r_img.content).hexdigest()
        assert img_sha not in seen_img_digests
        seen_img_digests.add(img_sha)

    # Same seed & chart type with different question types also yield distinct task_ids
    r_q1 = client.post("/api/generate", json={"seed": 202699, "chart_type": "bar", "question_type": "value_lookup"})
    r_q2 = client.post("/api/generate", json={"seed": 202699, "chart_type": "bar", "question_type": "difference"})
    assert r_q1.json()["task"]["task_id"] != r_q2.json()["task"]["task_id"]

    # Static dataset image retains max-age=86400 cache header
    r_static = client.get(f"/api/tasks/{tasks[0].task_id}/image")
    assert r_static.status_code == 200
    assert "max-age=86400" in r_static.headers["cache-control"]

    # Scatter correlation rule hint added only when include_rule_hint=True
    sc_spec = generate_chart_spec(912345, ChartType.SCATTER, QuestionType.TREND_DIRECTION, Difficulty.MEDIUM)
    sc_ans = compute_answer(sc_spec, QuestionType.TREND_DIRECTION)
    q_default = format_question_text(sc_spec, QuestionType.TREND_DIRECTION, sc_ans)
    q_live = format_question_text(sc_spec, QuestionType.TREND_DIRECTION, sc_ans, include_rule_hint=True)
    assert "normalized slope > 0.35" not in q_default
    assert "normalized slope > 0.35" in q_live
