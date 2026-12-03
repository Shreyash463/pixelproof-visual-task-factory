# PixelProof

> **Synthetic charts. Provable answers. Real model failures.**
> Built for **Innodata AI Hackathon 2026 — Track 2: Visual Task Factory**.

PixelProof is an end-to-end visual benchmark factory that synthesizes realistic business and operations charts from a single deterministic `ChartSpec`, derives provable reference answers and rationales without touching any LLM, independently verifies every rendered PNG using a zero-ML pixel reader and differential solver, and evaluates frontier multimodal models while isolating true visual grounding from text priors.

## Architecture

```mermaid
flowchart LR
    Seed["Master Seed (20260401)"] --> Spec["ChartSpec (Pydantic)"]
    Spec --> Render["Matplotlib Agg Renderers (6 chart types, 13 challenges)"]
    Render --> PNG["Optimized PNG (1000x640, ~20.7 KB avg)"]
    Spec --> Primary["Primary Pure Solver + Rationale"]
    PNG --> PixelReader["Zero-ML Pixel Reader (Pillow + NumPy)"]
    PixelReader --> Recompute["Recomputed Answer from Pixels"]
    Spec --> Diff["Differential Second Solver"]
    Spec --> Margin["Margin & Uniqueness Gates"]
    Primary --> Gate{"All 4 Checks Pass?"}
    Recompute --> Gate
    Diff --> Gate
    Margin --> Gate
    Gate -- Yes --> Eval["Resumable Gemini Evaluator (Text-Only + Vision)"]
    Eval --> Report["summary.json + RESULTS.md"]
    Report --> UI["FastAPI + React 18 Evaluation Lab"]
```

## Quickstart

### 1. Backend Setup & Full Pipeline

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Create `.env` (or `.env.txt` / `.env.txt.txt` on Windows) from `.env.example` and add your `GEMINI_API_KEY`. Then run:

```bash
# Offline deterministic smoke check (no API key needed)
python -m pixelproof all --mock

# Live Gemini evaluation (resumable, free-tier rate-limited)
python -m pixelproof generate
python -m pixelproof validate
python -m pixelproof evaluate
python -m pixelproof report
```

### 2. Frontend Build & Launch Server

```bash
cd frontend
npm install
npm run build
cd ..
python -m pixelproof serve --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

## CLI Reference

| Command | Description |
| --- | --- |
| `python -m pixelproof generate [--seed N] [--count N]` | Deterministically synthesize & verify `tasks.jsonl` + PNGs |
| `python -m pixelproof validate` | Re-verify existing PNGs and write `data/exports/validation_report.json` |
| `python -m pixelproof evaluate [--mock] [--secondary-limit N]` | Run resumable text-only + vision evaluations into `data/results/*.jsonl` |
| `python -m pixelproof report` | Aggregate `data/results/summary.json` and `docs/RESULTS.md` |
| `python -m pixelproof serve [--host H] [--port P]` | Serve FastAPI API and built React frontend |
| `python -m pixelproof all [--mock]` | Run `generate -> validate -> evaluate -> report` end-to-end |

## Key Headline Findings (`summary.json`)

- **Verified Dataset:** `216` tasks across 6 chart types, 11 question types, 3 difficulty tiers, and 13 visual challenges (`167` tasks / `77.3%` include ≥1 challenge).
- **Independent Verification:** `100.00%` pass rate across `render_fidelity`, `answer_recomputed`, `differential_check`, and `uniqueness_and_margin` (`216/216` pixel-verified, mean pixel error `0.322%`, max `1.386%`).
- **Text-Only Control (`gemini-3.5-flash-lite`, `216/216`):** `21.30%` (`46/216`, 95% CI `[16.36%, 27.23%]`) vs `11.00%` random-chance baseline; **170 / 216** tasks form the image-required core.
- **`gemini-3.5-flash-lite` (Vision, `216/216` complete):** **`85.65%`** overall (`185/216`, 95% CI `[80.35%, 89.70%]`) and **`85.29%`** on the image-required core (`145/170`), `0` parse failures.
- **Top Failure Drivers:** `reference_line_threshold` (`-12.78pp` accuracy drop), `count_above_threshold` (`64.71%`), `rank_k` (`61.11%`), `scatter` (`75.00%`), and `sum_or_total` (`73.91%`).
- **Secondary Model (`gemini-3.8-flash`):** `0/40` covered (`partial` due to upstream `503`/`504` and free-tier `429` daily quota exhaustion).

## Project Structure

- `pixelproof/` — Core Python package (`generator/`, `questions/`, `validation/`, `evaluation/`, `api/`, `cli.py`)
- `tests/` — Pytest suite covering determinism, challenge visibility, pixel reader, scoring, rate limiter, and FastAPI security
- `frontend/` — React 18 + Vite + TypeScript + Tailwind + GSAP + Lenis evaluation lab UI
- `data/` — Committed `tasks.jsonl`, 216 optimized PNGs (`4.37 MB`), `validation_report.json`, JSONL predictions, and `summary.json`
- `docs/` — [REPORT.md](file:///c:/Visual%20task%20Factory/docs/REPORT.md), [RESULTS.md](file:///c:/Visual%20task%20Factory/docs/RESULTS.md), [ARCHITECTURE.md](file:///c:/Visual%20task%20Factory/docs/ARCHITECTURE.md), [DATASET_CARD.md](file:///c:/Visual%20task%20Factory/docs/DATASET_CARD.md), [DECISIONS.md](file:///c:/Visual%20task%20Factory/docs/DECISIONS.md), [DEMO_SCRIPT.md](file:///c:/Visual%20task%20Factory/docs/DEMO_SCRIPT.md)

## Limitations

- Synthetic `matplotlib` styling does not capture every real-world PDF layout, hand-drawn annotation, or multi-panel dashboard artifact.
- Free-tier daily quota limits prevented completing the 40-task `gemini-3.8-flash` secondary comparison in this run; the resumable runner allows seamless completion once quota resets.

## License

MIT
