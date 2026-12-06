# PixelProof — Hackathon Submission Kit (Innodata AI Hackathon 2026 — Track 2: Visual Task Factory)

## One-Line Pitch
**PixelProof: Synthetic charts with provably correct answers and independent pixel-level verification that expose where frontier multimodal models silently fail.**

## Short Description (~150 words)
PixelProof is an automated Visual Task Factory for **Innodata AI Hackathon 2026 (Track 2)** targeting AI analyst copilots reading enterprise and operational charts. Starting from a single deterministic `ChartSpec`, PixelProof synthesizes `312` business, healthcare, energy, agriculture, and Indian-context charts (`216` standard + `96` stacked hard split) across 6 chart types, 11 reasoning question types, and 13 visual challenges. Reference answers are verified without any LLM by a non-ML pixel checker that re-reads plotted values directly from PNG pixels (`100.00%` pass, `0.339%` mean error), recomputes answers from those recovered values, runs a separate differential solver, checks separation margins, and enforces `name_color_consistency`. Full `312/312` text-only control (`19.87%` vs `11.22%` chance) isolates `250` image-required tasks. On paired `250`-task evaluations (`MIN_TASKS_FOR_COMPARISON = 30`), `gemini-3.1-flash-lite` (`76.40%`) and `gemini-3.5-flash-lite` (`74.80%`) agree closely (`Δ = +1.60pp`, McNemar *p* = `0.57`) while both collapse by ~29–30pp from the standard split (`85.5%` / `83.8%`) to the stacked hard split (`55.8%` / `54.5%`).

## Detailed Description (~400 words)

### Problem & Application Domain
AI analyst copilots routinely summarize financial decks, hospital ward occupancy dashboards, power-grid outputs, retail fulfillment metrics, and public-sector reports directly from embedded chart images. When a multimodal model misreads a truncated y-axis, miscounts points above a target line, confuses similarly colored series, or accepts a misleading headline over plotted bars, the failure is silent: the generated prose sounds confident while corrupting budgets, staffing plans, or compliance filings.

### Approach & Pipeline Architecture
1. **Deterministic `ChartSpec` Generation & Hard Split:** A Pydantic `ChartSpec` acts as the single source of truth across `6` chart families (`bar`, `grouped_bar`, `stacked_bar`, `line`, `pie_donut`, `scatter`), `11` reasoning question types, `3` difficulty tiers, and `13` composable visual challenges (`84.3%` challenged). Alongside `216` `standard` tasks (seed `20260401`), `96` `hard` split tasks (seed `20269001`) stack `>= 2` challenges (always `no_data_labels`), `10–13` categories or `3–5` series, tighter separation margins (`0.04 * span`), and `anti_leak_v2` distractor controls.
2. **Independent Five-Gate Verification (`1,560 / 1,560` checks pass):** Every accepted task passes five deterministic gates without involving any LLM:
   - **`render_fidelity` (`100.00%`):** A non-ML Pillow/NumPy pixel checker locates the `#1F2937` plot spine box directly from RGB pixels, segments bars/markers/wedges by palette color, and recovers plotted values within `0.339%` mean error (`1.467%` max, limit `1.500%`).
   - **`answer_recomputed` (`100.00%`):** Recomputes answers directly from pixel-recovered values.
   - **`differential_check` (`100.00%`):** Verifies results using a second independent solver implementation.
   - **`uniqueness_and_margin` (`100.00%`):** Enforces zero ranking ties and clear visual gaps.
   - **`name_color_consistency` (`100.00%`):** Forbids color words in legend/category labels.
   - **Text-Only Control (`312/312`):** Evaluates questions without images (`19.87%` vs `11.22%` chance), isolating **`250 / 312` Image-Required Core** tasks (`docs/LEAKAGE_ANALYSIS.md`).

### Key Empirical Findings
- **Paired Comparison (`MIN_TASKS_FOR_COMPARISON = 30`):** On the identical `250` Image-Required Core tasks, `gemini-3.1-flash-lite` (`76.40%`, 95% CI `[70.8%, 81.2%]`; `78.21%` all `312`) and `gemini-3.5-flash-lite` (`74.80%`, `[69.1%, 79.8%]`; `75.64%` all `312`) show a paired Newcombe difference of `+1.60 pp` (`[-2.58, +5.79] pp`, exact McNemar *p* = `0.5716`). Three smaller Flash probe runs (`gemini-4-hydrogen` `n=12`, `gemini-3.6-flash` `n=8`, `gemini-3.5-flash` `n=5`) are unranked due to free-tier caps.
- **Standard-to-Hard Collapse & Unconfounded Challenges:** Both full models suffer a ~29–30pp collapse on the stacked `hard` split (`85.5% -> 55.8%` on `3.1-flash-lite`; `83.8% -> 54.5%` on `3.5-flash-lite`). Evaluating challenges strictly within `Standard` (`with - without`) reveals no single challenge significantly breaks `gemini-3.1-flash-lite` in isolation (`no_data_labels` `-7.0pp` `[-21.8, +3.7]`); rather, stacking challenges with multi-step arithmetic drives failure.

### Honest Limitations
Prompt JSON ordering (`"answer"` requested before `"brief_reason"`), small unranked probe sizes (`< 30` on Flash-class runs), hard-split measurement limited to the two `312/312` models, synthetic-to-real gap, and free-tier quota limits.

## Tech Stack
Python 3.11+, FastAPI, Pydantic v2, matplotlib, NumPy, Pillow, `google-genai`, pytest, ruff, React 18, Vite, TypeScript, Tailwind CSS, GSAP, Lenis, Vitest, Docker, Render Blueprint, GitHub Actions.

## Links & Team
- **Repository:** https://github.com/Shreyash463/pixelproof-visual-task-factory
- **Live Web App:** https://pixelproof-visual-task-factory.onrender.com
- **Demo Video:** https://drive.google.com/file/d/1bsJkubywVqyeiMoMfp5mRB_XnV1PXkZ2/view?usp=sharing
- **License:** MIT ([LICENSE](file:///c:/Visual%20task%20Factory/LICENSE))
- **Team:** Solo Engineer — Shreyash Dixit
