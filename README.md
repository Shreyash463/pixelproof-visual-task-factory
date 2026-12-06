# PixelProof

[![PixelProof CI](https://github.com/Shreyash463/pixelproof-visual-task-factory/actions/workflows/ci.yml/badge.svg)](https://github.com/Shreyash463/pixelproof-visual-task-factory/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Render-orange)](https://pixelproof-visual-task-factory.onrender.com)

> **Synthetic charts. Provable answers. Real model failures.**  
> *Innodata AI Hackathon 2026 — Track 2: Visual Task Factory*  
> **Live App:** https://pixelproof-visual-task-factory.onrender.com | **Demo Video:** PASTE_VIDEO_URL_HERE

## Results at a Glance

- **Corpus & Splits:** `312` verified tasks (`216` standard + `96` stacked hard-split), `84.3%` (`263/312`) with `>= 1` visual challenge (`6.79 MB` PNG bundle).
- **Non-ML Independent Verification:** `100.00%` (`1,560/1,560` checks) across 5 deterministic gates (`0.339%` mean pixel error, `1.467%` max, threshold `1.500%`).
- **Text-Only Control (`312/312`):** `19.87%` overall (`[15.8%, 24.7%]` vs `11.22%` random chance), isolating **`250 / 312` Image-Required Core** tasks (`173` standard, `77` hard).
- **Paired Full-Corpus Comparison (`250` shared core tasks):** `gemini-3.1-flash-lite` = **`76.40%`** (`191/250`) vs `gemini-3.5-flash-lite` = **`74.80%`** (`187/250`); paired Δ = `+1.60 pp` (`[-2.58, +5.79] pp`, McNemar *p* = `0.5716`).
- **Standard vs. Hard Split Collapse (`~29–30pp`):** `gemini-3.1-flash-lite` drops `85.5% -> 55.8%`; `gemini-3.5-flash-lite` drops `83.8% -> 54.5%` (while 3 Flash probe runs `n <= 12` are unranked).

## Overview & Architecture

PixelProof synthesizes business and operational charts from a deterministic `ChartSpec`, derives provable answers without touching any LLM, re-reads the plotted values directly from the image pixels with a non-ML checker alongside four other deterministic checks, and benchmarks multimodal models while isolating true visual grounding from text priors.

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

## Unconfounded Challenge Finding (`with - without`; negative = worse)

Evaluating single challenges strictly within the `standard` split (`n = 216`) avoids confounding with the `hard` split (where every task stacks `>= 2` challenges including `no_data_labels`). On `gemini-3.1-flash-lite`, no single challenge reaches statistical significance alone inside `standard` (all 13 CIs cross `0`, e.g., `no_data_labels` `-7.0pp` `[-21.8, +3.7]`, `misleading_title` `-7.2pp` `[-23.3, +4.0]`), and `(split, question_type)` stratified CIs cross `0` across both compared models. The ~29–30 percentage point drop occurs when multiple visual perturbations stack with multi-step arithmetic and tighter margins in the `hard` split.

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

## CLI & Deployment

| Command | Purpose |
| --- | --- |
| `python -m pixelproof generate [--hard-only] [-n N] [--seed S]` | Synthesize & pixel-verify the `standard` corpus or append `hard` split |
| `python -m pixelproof validate` | Re-run all 5 deterministic gates over `data/tasks/tasks.jsonl` |
| `python -m pixelproof evaluate [--mock] [--secondary-limit N]` | Run resumable, rate-limited Gemini evaluation (text-only + multi-model image) |
| `python -m pixelproof report` | Generate `data/results/summary.json` and `docs/RESULTS.md` |
| `python -m pixelproof serve` | Serve the FastAPI API and built React frontend on port `8000` |
| `python scripts/set_urls.py <live_url> <video_url>` | Patch live and demo video URL placeholders across docs |

See [docs/DEPLOY.md](file:///c:/Visual%20task%20Factory/docs/DEPLOY.md) for Render Blueprint deployment instructions (`LIVE_EVAL_DAILY_CAP=20`).

## Verification

- **Python checks:** `.\.venv\Scripts\python.exe -m ruff check pixelproof tests scripts` and `.\.venv\Scripts\python.exe -m pytest --cov=pixelproof`.
- **Frontend checks:** `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd test`, `npm.cmd run build`.

## Repository Layout

- `pixelproof/` — Generator, pure question engine, 5-gate validation, evaluation runner/stats, and FastAPI server.
- `frontend/` — React 18 + Vite + TypeScript + Tailwind + GSAP + Lenis web interface.
- `data/` — Committed `tasks.jsonl` (`312` tasks), `312` optimized PNGs (`6.79 MB`), `validation_report.json`, JSONL predictions, and `summary.json`.
- `docs/` — [REPORT.md](file:///c:/Visual%20task%20Factory/docs/REPORT.md), [RESULTS.md](file:///c:/Visual%20task%20Factory/docs/RESULTS.md), [LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md), [DEPLOY.md](file:///c:/Visual%20task%20Factory/docs/DEPLOY.md), [SUBMISSION_CHECKLIST.md](file:///c:/Visual%20task%20Factory/docs/SUBMISSION_CHECKLIST.md), [ARCHITECTURE.md](file:///c:/Visual%20task%20Factory/docs/ARCHITECTURE.md), [DATASET_CARD.md](file:///c:/Visual%20task%20Factory/docs/DATASET_CARD.md), [DECISIONS.md](file:///c:/Visual%20task%20Factory/docs/DECISIONS.md), [DEMO_SCRIPT.md](file:///c:/Visual%20task%20Factory/docs/DEMO_SCRIPT.md).

## Limitations

1. **Evaluation Prompt JSON Field Ordering:** The evaluation prompt (`PROMPT_VERSION = v1.0`) requests `"answer"` before `"brief_reason"`, so models occasionally commit to a wrong answer token and then reason their way to the correct value inside `brief_reason` (observed explicitly in long failure explanations such as `pp_0139e390`). This ordering can understate model capability and is documented for future reasoning-first ablations (existing results were left untouched).
2. **Small Probe Coverage for Secondary Flash Models:** `gemini-4-hydrogen` (`12`), `gemini-3.6-flash` (`8`), and `gemini-3.5-flash` (`5`) remain below `MIN_TASKS_FOR_COMPARISON = 30` and are isolated as unranked probe runs.
3. **Hard-Split Evaluation Scope:** The ~29–30pp Standard-to-Hard collapse is measured strictly on the two models covering all `312` tasks (`gemini-3.1-flash-lite`: `312/312`; `gemini-3.5-flash-lite`: `312/312`).
4. **Synthetic-to-Real Gap:** Matplotlib `Agg` plots do not replicate every multi-panel executive PDF layout, embedded table hybrid, or scanned hand annotation.
5. **Free-Tier Quota Caps:** Daily and per-minute API limits on Google AI Studio restrict interactive and batch throughput (`LIVE_EVAL_DAILY_CAP = 20` on the web deployment).

## License

MIT License © 2026 Shreyash Dixit ([LICENSE](file:///c:/Visual%20task%20Factory/LICENSE))
