# Architectural & Engineering Decisions

This log records key design decisions made autonomously during implementation.

## 1. Environment File Discovery (`.env`, `.env.txt`, `.env.txt.txt`)
- Windows hides trailing file extensions by default, causing `.env.txt` files created in Notepad to be saved as `.env.txt.txt`.
- `pixelproof/config.py` explicitly scans `[".env", ".env.txt", ".env.txt.txt"]` in priority order and loads whichever exists first, while `.gitignore` excludes `.env` and `.env.*` (except `.env.example`).

## 2. Deterministic Pixel-Verified Rendering & PNG Size Optimization
- Renderers use `matplotlib` (`Agg` backend) at fixed `1000x640` (`100` DPI) with `DejaVu Sans` (`normal` / `bold` weights to avoid font-substitution warnings).
- Plot interiors use `#F4F6FA` bounded on all four sides by `2.2px` `#1F2937` spines so `pixelproof/validation/render_fidelity.py` locates the exact plot box directly from RGB pixels, even after `low_res_or_jpeg_noise` degradation.
- Palette quantization (`Image.quantize(colors=128, dither=Dither.NONE)`) cuts average PNG size from ~79 KB to ~21 KB (total 4.37 MB for 216 tasks, under the 25 MB repo budget) without sacrificing pixel-reading accuracy.

## 3. Pure `ChartSpec` -> Answer Coupling & `pie_donut` Semantics
- Query targets (series index, category indices, rank `k`, comparison direction) are derived purely from `ChartSpec.seed` inside `derive_query_plan(spec, question_type)`. This lets `answers.py`, `differential.py`, and pixel-recomputed `answers.py(recovered_spec)` share zero mutable state.
- For `pie_donut`, slices represent integer percentage shares summing to `100%` (minimum slice `5%`, minimum pairwise gap `4` percentage points) because relative angles—not raw unprinted totals—are visually encoded when `no_data_labels` is active.

## 4. Numeric Tolerance Policy
- Default tolerance is `max(0.5 * minor_grid_step, 0.01 * axis_span)`.
- Specific exceptions for statistical fairness: `count_above_threshold` uses `0.0` (exact integer count, safeguarded by `>= 3.5%` threshold clearance); `ratio_or_percent_change` uses `2.0` percentage points; `pie_donut` / `share_of_total` uses `1.5` percentage points; `log_scale` uses `max(base_tol, 0.05 * span)`; `sum_or_total` uses `max(base_tol, 0.02 * span)`.

## 5. Runtime Gemini Model Discovery & Free-Tier Quota Protection
- `discover_models()` queries `client.models.list()` at runtime, excludes deprecated `2.5`/`2.0`/`1.5`/`1.0`, embedding, TTS, and image-generation models, and selects the latest available Flash-Lite vision model (`gemini-3.5-flash-lite`) as PRIMARY and best Flash vision model (`gemini-3.8-flash`) as SECONDARY.
- Calls run through a `12 RPM` token-bucket limiter with jittered exponential backoff on transient `429/503`, and immediately checkpoint every response into append-only JSONL files (`data/results/{model}.jsonl`) so interrupted runs resume idempotently.

## 6. Windows Application Control (WDAC) Rollup Override
- Windows Security Application Control blocks loading unsigned native `.node` DLLs (`@rollup/rollup-win32-x64-msvc`).
- `frontend/package.json` uses `"overrides": { "rollup": "npm:@rollup/wasm-node@4.69.3" }` so Vite and Vitest run via Rollup's official pure-WebAssembly runtime cross-platform without altering OS security policy.
