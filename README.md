# PixelProof

> **Synthetic charts. Provable answers. Real model failures.**  
> *Innodata AI Hackathon 2026 — Track 2: Visual Task Factory*

PixelProof is an end-to-end visual benchmark factory that synthesizes realistic business and operations charts from a single deterministic `ChartSpec`, derives provable reference answers and rationales without touching any LLM, independently re-reads the plotted values directly from the image pixels with a non-ML checker (`render_fidelity`) alongside four other deterministic checks, and evaluates multiple frontier multimodal models while isolating true visual grounding from text priors.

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
- **Multi-Model Evaluation Headline (Image-Required Core Accuracy):**
  - `gemini-3.1-flash-lite` (`312/312` complete): **`76.40%`** core (`191/250`, 95% CI `[70.8%, 81.2%]`; All Tasks `78.21%`) — **Standard Core `85.5%`** vs **Hard Core `55.8%`** (`-29.7pp` drop); weakest on `scatter` (`66.67%`) and `rank_k` (`48.15%`); significant challenge penalties on `no_data_labels` (`+22.0pp`, Newcombe 95% CI `[+12.7, +31.2]pp`), `misleading_title` (`+16.7pp`, `[+6.4, +27.5]pp`), and `reference_line_threshold` (`+11.6pp`, `[+0.1, +24.8]pp`).
  - `gemini-3.5-flash-lite` (`151/312` non-stale standard, quota-limited): **`88.80%`** core (`111/125`; All Tasks `89.40%`).
  - `gemini-4-hydrogen` (`12/108` quota-limited): **`100.00%`** (`8/8` core, `12/12` all; avg latency `30.4s`).
  - `gemini-3.6-flash` (`8/108` quota-limited): **`100.00%`** (`5/5` core, `8/8` all; avg latency `53.5s`).
  - `gemini-3.5-flash` (`5/108` quota-limited): **`100.00%`** (`4/4` core, `5/5` all; avg latency `53.4s`).
  - `16` real cross-model disagreement tasks documented between `gemini-3.1-flash-lite` and stronger/peer models (`pp_01486d4a`, `pp_0138dd1d`, `pp_01390412`, etc.).

## Quickstart (Windows & Cross-Platform)

```powershell
# 1. Create virtual environment & install Python package + dev tooling
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Configure API key in .env, .env.txt, or .env.txt.txt (optional for offline features)
# GEMINI_API_KEY=...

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
- `GET /api/meta` — Dataset version, split counts (`standard_tasks`, `hard_tasks`), checks (`5 * total`), model coverages, live quota
- `GET /api/tasks` — Filter by `split`, `chart_type`, `question_type`, `difficulty`, `challenge`, `q`
- `GET /api/tasks/{task_id}` & `GET /api/tasks/{task_id}/image` — Full provenance & ETag-cached PNG
- `GET /api/results/summary` & `GET /api/results/failures` — Real benchmark aggregates (split-aware, Newcombe CIs, disagreements)
- `POST /api/generate` & `POST /api/evaluate-one` — Live verified generation & quota-guarded Gemini test
- `GET /api/dataset/download` — Streaming `.zip` bundle (tasks JSONL, PNGs, validation & summary reports)

## Verification

- **Python checks:** `.\.venv\Scripts\python.exe -m ruff check pixelproof tests scripts` and `.\.venv\Scripts\python.exe -m pytest --cov=pixelproof` (20 tests, ~91% coverage).
- **Frontend checks:** `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd test` (6 Vitest tests), `npm.cmd run build`.

## Repository Layout

- `pixelproof/` — Generator (`themes.py`, `challenges.py`, `specs.py`, `renderers/`), Questions (`answers.py`, `templates.py`), Validation (`render_fidelity.py`, `name_color.py`, `differential.py`, `uniqueness.py`, `margin.py`, `pipeline.py`), Evaluation (`adapters/`, `ratelimit.py`, `scoring.py`, `runner.py`, `stats.py`), and FastAPI server (`api/`).
- `frontend/` — React 18 + Vite + TypeScript + Tailwind + GSAP + Lenis web interface.
- `data/` — Committed `tasks.jsonl` (`312` tasks), `312` optimized PNGs (`6.79 MB`), `validation_report.json`, JSONL predictions, and `summary.json`.
- `docs/` — [REPORT.md](file:///c:/Visual%20task%20Factory/docs/REPORT.md), [RESULTS.md](file:///c:/Visual%20task%20Factory/docs/RESULTS.md), [LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md), [ARCHITECTURE.md](file:///c:/Visual%20task%20Factory/docs/ARCHITECTURE.md), [DATASET_CARD.md](file:///c:/Visual%20task%20Factory/docs/DATASET_CARD.md), [DECISIONS.md](file:///c:/Visual%20task%20Factory/docs/DECISIONS.md), [DEMO_SCRIPT.md](file:///c:/Visual%20task%20Factory/docs/DEMO_SCRIPT.md).

## Limitations

- Synthetic `matplotlib` styling does not capture every real-world PDF layout, hand-drawn annotation, or multi-panel dashboard artifact.
- Free-tier daily API quota limits restricted `gemini-3.5-flash-lite` (151 non-stale standard tasks), `gemini-4-hydrogen` (12), `gemini-3.6-flash` (8), and `gemini-3.5-flash` (5), whereas `gemini-3.1-flash-lite` completed all `312/312` tasks. All partial runs checkpoint cleanly in JSONL and resume without duplicate calls once quota resets.

## License

MIT License © 2026 Shreyash Dixit ([LICENSE](file:///c:/Visual%20task%20Factory/LICENSE))
