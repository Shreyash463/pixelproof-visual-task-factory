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
