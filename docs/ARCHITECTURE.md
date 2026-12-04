# PixelProof Architecture

## System Overview

```mermaid
flowchart LR
    Seed["Master Seed & Stratification"] --> Spec["ChartSpec (Pydantic)"]
    Spec --> Render["Matplotlib Agg Renderers (6 types + 13 challenges)"]
    Render --> PNG["Optimized PNG (1000x640)"]
    Spec --> PrimaryAns["Primary Pure Answer + Rationale"]
    PNG --> PixelReader["Non-ML Pixel Checker (Pillow + NumPy)"]
    PixelReader --> Recompute["Recomputed Answer from Pixels"]
    Spec --> DiffAns["Differential Second Solver"]
    Spec --> MarginUniq["Uniqueness, Margin & Name-Color Checks"]
    PrimaryAns --> Gate{"Checks 1-5 Pass?"}
    Recompute --> Gate
    DiffAns --> Gate
    MarginUniq --> Gate
    Gate -- No --> Retry["Derived Seed Retry"]
    Gate -- Yes --> Store["tasks.jsonl + data/images/"]
    Store --> Eval["Resumable Evaluator (Text-Only + Vision)"]
    Eval --> Stats["summary.json + RESULTS.md"]
    Store --> API["FastAPI + React Lab UI"]
    Stats --> API
```

## Module Responsibilities

- `pixelproof/generator/`: Realistic business/Indian-context themes (`themes.py`), 13 composable visual challenges (`challenges.py`), stratified spec synthesis (`specs.py`), and 6 deterministic chart renderers (`renderers/`).
- `pixelproof/questions/`: Chart-to-question compatibility and complexity formula (`types.py`), pure deterministic answer & rationale engine (`answers.py`), and paraphrase templates (`templates.py`).
- `pixelproof/validation/`: Independent non-ML pixel checker (`render_fidelity.py`), margin/uniqueness gates (`margin.py`, `uniqueness.py`), second-implementation solver (`differential.py`), name-color consistency guard (`name_color.py`), text-only baseline analyzer (`text_only.py`), and orchestrator (`pipeline.py`).
- `pixelproof/evaluation/`: Model adapter abstraction (`adapters/`), token-bucket + backoff (`ratelimit.py`), versioned prompt (`prompts.py`), strict+fallback scoring (`scoring.py`), resumable JSONL runner (`runner.py`), and Wilson CI + challenge penalty aggregator (`stats.py`).
- `pixelproof/api/`: FastAPI backend (`app.py`), security headers & quota tracker (`security.py`), in-memory index & LRU ephemeral cache (`state.py`), and typed routes (`routes/`).
- `frontend/`: React 18 + Vite + TypeScript + Tailwind + GSAP ScrollTrigger + Lenis UI served statically by FastAPI at `/` in production.
