# PixelProof

> **Synthetic charts. Provable answers. Real model failures.**  
> *Innodata AI Hackathon 2026 — Track 2: Visual Task Factory*

PixelProof is an end-to-end visual benchmark factory that synthesizes realistic business and operations charts from a single deterministic `ChartSpec`, derives provable reference answers and rationales without touching any LLM, independently re-reads the plotted values directly from the image pixels with a non-ML checker (`render_fidelity`) alongside four other deterministic checks, and evaluates frontier multimodal models while isolating true visual grounding from text priors.

## Architecture

```mermaid
flowchart LR
    Spec["ChartSpec JSON (Seeded)"] --> Render["Agg PNG Renderer (1000x640)"]
    Spec --> Primary["Primary Pure Answer & Rationale"]
    PNG["Rendered Chart PNG"] --> PixelReader["Non-ML Pixel Checker (Pillow + NumPy)"]
    PixelReader --> Recomp["Pixel-Recomputed Answer"]
    Spec --> Diff["Differential Second Solver"]
    Spec --> Margin["Uniqueness, Margin & Name-Color Checks"]
    Primary --> Gate{"5 Deterministic Gates Pass?"}
    Recomp --> Gate
    Diff --> Gate
    Margin --> Gate
    Gate -- No --> Retry["Deterministic Derived Seed Retry"]
    Gate -- Yes --> Corpus["tasks.jsonl (312 tasks: 216 std + 96 hard)"]
    Corpus --> Eval["Resumable Multi-Model Gemini Evaluator"]
    Eval --> Summary["summary.json + docs/RESULTS.md"]
```

## Snapshot (v2.0.0 — Verified Run Outputs)

- **Verified Dataset:** `312` tasks (`216` standard + `96` hard split; `6` chart types × `11` question types), `263/312` (`84.3%`) with `≥ 1` composable visual challenge (`6.79 MB` total PNG bundle, `22.3 KB` avg).
- **Independent Verification (`1,560 / 1,560` checks):** `100.00%` pass rate across `render_fidelity` (`312/312` pixel-verified; mean error `0.339%`, max `1.467%`, limit `1.500%`), `answer_recomputed`, `differential_check`, `uniqueness_and_margin`, and `name_color_consistency`.
- **Text-Only Control Baseline (`312/312` complete):** `19.87%` overall accuracy (95% Wilson CI `[15.8%, 24.7%]` vs `11.22%` chance baseline), isolating **`250 / 312` Image-Required Core** tasks (`173/216` standard, `77/96` hard). Leakage breakdown documented in [docs/LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md).
- **Compared Models (`MIN_TASKS_FOR_COMPARISON = 30`, Headline: Image-Required Core):**
  - `gemini-3.1-flash-lite` (`312/312` complete): **`76.40%`** core (`191/250`, 95% CI `[70.8%, 81.2%]`; All Tasks `78.21%`) — **Standard Core `85.5%`** (`148/173`) -> **Hard Core `55.8%`** (`43/77`), a `-29.7pp` drop; avg latency `8,033 ms`.
  - `gemini-3.5-flash-lite` (`312/312` complete): **`74.80%`** core (`187/250`, 95% CI `[69.1%, 79.8%]`; All Tasks `75.64%`) — **Standard Core `83.8%`** (`145/173`) -> **Hard Core `54.5%`** (`42/77`), a `-29.3pp` drop; avg latency `9,917 ms`.
  - **Paired Comparison on identical 250 core tasks (Newcombe Method 10 / McNemar exact):** `gemini-3.1-flash-lite` vs `gemini-3.5-flash-lite` = `+1.60 pp` (95% CI `[-2.58, +5.79] pp`, *p* = `0.5716`; both right = `175`, only `3.1` = `16`, only `3.5` = `12`, both wrong = `47`).
  - **Probe runs (`< 30` tasks, not compared/ranked):** `gemini-4-hydrogen` (`n=12`), `gemini-3.6-flash` (`n=8`), `gemini-3.5-flash` (`n=5`) — stopped early by free-tier Flash quota.
- **Unconfounded Challenge Finding (sign: `with - without`, negative = worse):** Within the `standard` split, no single challenge breaks `gemini-3.1-flash-lite` significantly on its own (all 13 CIs cross zero; e.g. `no_data_labels` `-7.0pp` `[-21.8, +3.7]`, `misleading_title` `-7.2pp` `[-23.3, +4.0]`), and `(split, question_type)` stratified CIs likewise cross zero across both models. The large accuracy collapse (`~29–30pp`, measured on both `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite`) occurs when **multiple visual challenges stack with multi-step arithmetic/ranking (`sum_or_total`, `rank_k`, `count_above_threshold`) in the `hard` split**.

## Quickstart (Windows & Cross-Platform)

```powershell
# 1. Create virtual environment & install Python package + dev tooling
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Configure API key in .env, .env.txt, or .env.txt.txt (optional for offline features)
# GEMINI_API_KEY=...
# LIVE_EVAL_DAILY_CAP=20

# 3. Run full pipeline (generate standard + --hard-only, validate, evaluate, report)
.\.venv\Scripts\python.exe -m pixelproof all
.\.venv\Scripts\python.exe -m pixelproof generate --hard-only
.\.venv\Scripts\python.exe -m pixelproof validate

# 4. Run frontend build & launch local web app
Push-Location frontend; npm.cmd install; npm.cmd run build; Pop-Location
.\.venv\Scripts\python.exe -m uvicorn pixelproof.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

## CLI Commands

| Command | Purpose |
| --- | --- |
| `python -m pixelproof generate [--hard-only] [-n N] [--seed S]` | Synthesize & pixel-verify the `standard` corpus or append `hard` split |
| `python -m pixelproof validate` | Re-run all 5 deterministic gates over `data/tasks/tasks.jsonl` |
| `python -m pixelproof evaluate [--mock] [--secondary-limit N]` | Run resumable, rate-limited Gemini evaluation (text-only + multi-model image) |
| `python -m pixelproof report` | Generate `data/results/summary.json` and `docs/RESULTS.md` |
| `python -m pixelproof serve` | Serve the FastAPI API and built React frontend on port `8000` |
| `python -m pixelproof all` | Run generate -> validate -> evaluate -> report end to end |

## Web Application & API Endpoints

- `GET /api/health` — Liveness & task count
- `GET /api/meta` — Dataset version, split counts (`standard_tasks`, `hard_tasks`), `models_compared`, `probe_runs`, `comparison_threshold=30`, live quota (`LIVE_EVAL_DAILY_CAP=20`)
- `GET /api/tasks` — Filter by `split`, `chart_type`, `question_type`, `difficulty`, `challenge`, `q`
- `GET /api/tasks/{task_id}` & `GET /api/tasks/{task_id}/image` — Full provenance & ETag-cached PNG
- `GET /api/results/summary` & `GET /api/results/failures` — Real benchmark aggregates (paired comparisons, within-split challenge deltas, task-grouped failures with MCQ choice text & pagination)
- `POST /api/generate` & `POST /api/evaluate-one` — Live verified generation & quota-guarded Gemini test (`requested_model`, `answered_by_model`, `fallback_used`)
- `GET /api/dataset/download` — Streaming `.zip` bundle (tasks JSONL, PNGs, validation & summary reports)

## Verification

- **Python checks:** `.\.venv\Scripts\python.exe -m ruff check pixelproof tests scripts` and `.\.venv\Scripts\python.exe -m pytest --cov=pixelproof` (`22` tests, `91%` coverage).
- **Frontend checks:** `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd test` (`6` Vitest tests), `npm.cmd run build`.

## Repository Layout

- `pixelproof/` — Generator (`themes.py`, `challenges.py`, `specs.py`, `renderers/`), Questions (`answers.py`, `templates.py`), Validation (`render_fidelity.py`, `name_color.py`, `differential.py`, `uniqueness.py`, `margin.py`, `pipeline.py`), Evaluation (`adapters/`, `ratelimit.py`, `scoring.py`, `runner.py`, `stats.py`), and FastAPI server (`api/`).
- `frontend/` — React 18 + Vite + TypeScript + Tailwind + GSAP + Lenis web interface.
- `data/` — Committed `tasks.jsonl` (`312` tasks), `312` optimized PNGs (`6.79 MB`), `validation_report.json`, JSONL predictions, and `summary.json`.
- `docs/` — [REPORT.md](file:///c:/Visual%20task%20Factory/docs/REPORT.md), [RESULTS.md](file:///c:/Visual%20task%20Factory/docs/RESULTS.md), [LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md), [DEPLOY.md](file:///c:/Visual%20task%20Factory/docs/DEPLOY.md), [ARCHITECTURE.md](file:///c:/Visual%20task%20Factory/docs/ARCHITECTURE.md), [DATASET_CARD.md](file:///c:/Visual%20task%20Factory/docs/DATASET_CARD.md), [DECISIONS.md](file:///c:/Visual%20task%20Factory/docs/DECISIONS.md), [DEMO_SCRIPT.md](file:///c:/Visual%20task%20Factory/docs/DEMO_SCRIPT.md).

## Limitations

- Synthetic `matplotlib` styling does not capture every real-world PDF layout, hand-drawn annotation, or multi-panel dashboard artifact.
- Only `gemini-3.1-flash-lite` (`312/312`) and `gemini-3.5-flash-lite` (`312/312`) reached the `MIN_TASKS_FOR_COMPARISON = 30` threshold; free-tier Flash-class quotas capped `gemini-4-hydrogen` (`12`), `gemini-3.6-flash` (`8`), and `gemini-3.5-flash` (`5`) as unranked probe runs. Hard-split conclusions are therefore measured strictly on the two full Flash-Lite models.

## License

MIT License © 2026 Shreyash Dixit ([LICENSE](file:///c:/Visual%20task%20Factory/LICENSE))
