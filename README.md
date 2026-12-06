# PixelProof

[![PixelProof CI](https://github.com/Shreyash463/pixelproof-visual-task-factory/actions/workflows/ci.yml/badge.svg)](https://github.com/Shreyash463/pixelproof-visual-task-factory/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Render-orange)](https://pixelproof-visual-task-factory.onrender.com)

> **Synthetic charts. Provable answers. Real model failures.**  
> **Team:** Clash Of Codes (Leader: Shreyash Dixit) — *Innodata AI Hackathon 2026, Track 2: Visual Task Factory*  
> **Live App:** https://pixelproof-visual-task-factory.onrender.com | **Demo Video:** https://drive.google.com/file/d/1bsJkubywVqyeiMoMfp5mRB_XnV1PXkZ2/view?usp=sharing | **Dataset Release (`v2.0.0`):** https://github.com/Shreyash463/pixelproof-visual-task-factory/releases/tag/v2.0.0

---

## Deliverable Index & Table of Contents

| Organizer Deliverable | Artifact / Link |
| --- | --- |
| **Runnable Source Code** | [`pixelproof/`](pixelproof/), [`frontend/`](frontend/), [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) |
| **Setup & 5-Minute Reproduction** | [Reproduce in 5 Minutes](#reproduce-in-5-minutes) (Docker zero-secret repro + local Windows/Linux CLI) |
| **Sample Outputs (`12` Curated Tasks)** | [`samples/`](samples/README.md) (`< 500 KB`, 2 per chart family across standard & hard) & [12 Failure Cases](evidence/failure_cases_12.md) |
| **Validation Evidence & Manual Fixes Log** | [`docs/VALIDATION_EVIDENCE.md`](docs/VALIDATION_EVIDENCE.md) & [`evidence/`](evidence/) (`pytest`, `ruff`, frontend, `validate`, CI runs) |
| **Mutation Testing Proof (`91.26%` Kill Rate)** | [`docs/MUTATION_TESTING.md`](docs/MUTATION_TESTING.md), [`pixelproof/validation/mutation.py`](pixelproof/validation/mutation.py), [`scripts/mutation_test.py`](scripts/mutation_test.py), [`evidence/mutation/`](evidence/mutation/mutation_report.json) |
| **Technical Explanation & Task Variation** | [`docs/TECHNICAL_EXPLANATION.md`](docs/TECHNICAL_EXPLANATION.md), [`docs/TASK_VARIATION.md`](docs/TASK_VARIATION.md), [`docs/REPORT.md`](docs/REPORT.md) |
| **Tools & Models Declaration** | [`docs/TOOLS_AND_MODELS_DECLARATION.md`](docs/TOOLS_AND_MODELS_DECLARATION.md) |
| **Solution Deck (11-Slide Organizer PDF)** | [`docs/PixelProof_Solution_Deck.pdf`](docs/PixelProof_Solution_Deck.pdf) & [Release `v2.0.0`](https://github.com/Shreyash463/pixelproof-visual-task-factory/releases/tag/v2.0.0) |
| **Demo Video (`02:08`, 1080p Captioned)** | [Watch Demo Video](https://drive.google.com/file/d/1bsJkubywVqyeiMoMfp5mRB_XnV1PXkZ2/view?usp=sharing) & [`demo/`](demo/narration.txt) (`pixelproof-demo.mp4` on Release `v2.0.0`) |
| **Live Web App & Dataset Archive** | https://pixelproof-visual-task-factory.onrender.com & [`pixelproof-v2.0.0-dataset.zip`](https://github.com/Shreyash463/pixelproof-visual-task-factory/releases/tag/v2.0.0) |

---

## Results at a Glance

- **Corpus & Splits:** `312` verified tasks (`216` standard + `96` stacked hard-split), `84.3%` (`263/312`) with `>= 1` visual challenge (`6.79 MB` PNG bundle).
- **Non-ML Independent Verification:** `100.00%` (`1,560/1,560` checks) across 5 deterministic gates (`0.339%` mean pixel error, `1.467%` max, threshold `1.500%`).
- **Mutation Testing:** `397 / 435` synthetic broken charts & corrupted answers killed (**`91.26%`** overall kill rate; **`100.0%`** across all 148 answer mutants).
- **Text-Only Control (`312/312`):** `19.87%` overall (`[15.8%, 24.7%]` vs `11.22%` random chance), isolating **`250 / 312` Image-Required Core** tasks (`173` standard, `77` hard).
- **Paired Full-Corpus Comparison (`250` shared core tasks):** `gemini-3.1-flash-lite` = **`76.40%`** (`191/250`) vs `gemini-3.5-flash-lite` = **`74.80%`** (`187/250`); paired Δ = `+1.60 pp` (`[-2.58, +5.79] pp`, McNemar *p* = `0.5716`).
- **Standard vs. Hard Split Collapse (`~29–30pp`):** `gemini-3.1-flash-lite` drops `85.5% -> 55.8%`; `gemini-3.5-flash-lite` drops `83.8% -> 54.5%` (while 3 Flash probe runs `n <= 12` remain unranked).

---

## Overview & Architecture

PixelProof synthesizes business and operational charts from a deterministic `ChartSpec`, derives provable answers without touching any LLM, re-reads plotted values directly from the PNG pixels alongside four other deterministic checks, and benchmarks multimodal models while separating visual grounding from text priors.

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
    Corpus --> Eval["Resumable Multi-Model Evaluator"]
    Eval --> Summary["summary.json + docs/RESULTS.md"]
```

---

## Unconfounded Challenge Finding (`with - without`; negative = worse)

Evaluating single challenges strictly within the `standard` split (`n = 216`) avoids confounding with the `hard` split (where every task stacks `>= 2` challenges including `no_data_labels`). On `gemini-3.1-flash-lite`, no single challenge reaches statistical significance alone inside `standard` (all 13 CIs cross `0`, e.g., `no_data_labels` `-7.0pp` `[-21.8, +3.7]`, `misleading_title` `-7.2pp` `[-23.3, +4.0]`), and `(split, question_type)` stratified CIs cross `0` across both compared models. The ~29–30 percentage point collapse occurs when multiple perturbations stack with multi-step arithmetic and tighter separation margins in the `hard` split.

---

## Reproduce in 5 Minutes

### Option A: Standardized Docker Environment (Zero API Key Required)

```bash
# 1. Build image (compiles React frontend + Python 3.13 runtime)
docker build -t pixelproof .

# 2. Deterministically regenerate all 312 charts, validate all 5 gates, and run offline MockAdapter eval
docker run --rm pixelproof sh -c "python -m pixelproof generate && python -m pixelproof generate --hard-only && python -m pixelproof validate && python -m pixelproof evaluate --mock --max-tasks 12 && python -m pixelproof report"

# 3. Serve the interactive web app on http://127.0.0.1:8000 (or: docker compose up)
docker run --rm -p 8000:8000 pixelproof
```

Using Docker Compose: `docker compose up` launches the web server; `docker compose --profile repro run --rm repro` runs the offline regeneration + verification pipeline. CI verifies hash-identical regeneration inside Docker on every push via the `docker-repro` job ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

### Option B: Local Python + Node Setup (Windows & Cross-Platform)

```powershell
# 1. Create virtual environment & install package + dev tools
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 2. Optional: configure GEMINI_API_KEY in .env, .env.txt, or .env.txt.txt for live calls

# 3. Run generation, validation, offline mock evaluation, and mutation suite
.\.venv\Scripts\python.exe -m pixelproof generate
.\.venv\Scripts\python.exe -m pixelproof generate --hard-only
.\.venv\Scripts\python.exe -m pixelproof validate
.\.venv\Scripts\python.exe -m pixelproof evaluate --mock --max-tasks 12
.\.venv\Scripts\python.exe -m scripts.mutation_test

# 4. Build frontend & launch local web app
Push-Location frontend; npm.cmd install; npm.cmd run build; Pop-Location
.\.venv\Scripts\python.exe -m uvicorn pixelproof.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

### Troubleshooting

- **Windows blocked `.exe` shims / PowerShell execution policy:** Always invoke Python tools as `.\.venv\Scripts\python.exe -m ...` (never `pip.exe` or `pytest.exe` directly), and use `npm.cmd` / `npx.cmd` instead of `npm.ps1`.
- **Docker Matplotlib font/cache warnings:** Set `MPLCONFIGDIR=/tmp/matplotlib` (already configured in [`Dockerfile`](Dockerfile)).
- **Render free-tier cold start:** https://pixelproof-visual-task-factory.onrender.com sleeps after 15 minutes of inactivity; the first request takes ~30–60s to wake.
- **No `GEMINI_API_KEY` set:** All generation, validation, mutation testing, web exploration, stored model results, and `--mock` evaluation run 100% offline. Live Lab returns cached answers or an honest `503`/`429` status without crashing.

---

## Verification & Quality Gates

- **Python Lint & Tests:** `.\.venv\Scripts\python.exe -m ruff check pixelproof tests scripts` & `.\.venv\Scripts\python.exe -m pytest --cov=pixelproof --cov-report=term-missing` (`27 passed`, `91%` coverage).
- **Frontend Suite:** `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd test` (`8 passed`), `npm.cmd run build`.
- **Dataset Integrity:** `.\.venv\Scripts\python.exe -m pixelproof validate` (`312/312` = `100.00%`, `0.339%` mean pixel error).

---

## Limitations

1. **Evaluation Prompt JSON Field Ordering:** Prompt `v1.0` requests `"answer"` before `"brief_reason"`, so models occasionally commit to a wrong answer token before computing the right value in `brief_reason` (`pp_0139e390`).
2. **Small Probe Coverage (`< 30` Tasks):** `gemini-4-hydrogen` (`12`), `gemini-3.6-flash` (`8`), and `gemini-3.5-flash` (`5`) remain unranked probe runs.
3. **Hard-Split Evaluation Scope:** The ~29–30pp Standard-to-Hard collapse is measured strictly on the two models covering all `312` tasks (`gemini-3.1-flash-lite` and `gemini-3.5-flash-lite`).
4. **Synthetic-to-Real Gap:** Matplotlib `Agg` plots isolate core chart grounding cleanly but do not replicate every multi-panel executive PDF layout or hand annotation.
5. **Free-Tier Quota Caps:** Daily and per-minute API limits restrict batch throughput (`LIVE_EVAL_DAILY_CAP = 20` on the web deployment).

---

## License

MIT License © 2026 Shreyash Dixit ([LICENSE](LICENSE))
