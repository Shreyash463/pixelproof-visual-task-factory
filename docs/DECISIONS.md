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

## 7. Multi-Model Evaluation Selection (`v2.0.0`)
- Runtime quota probing showed `gemini-3.8-flash` and `gemini-3.7-flash` returning `429 RESOURCE_EXHAUSTED` on the free tier while `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.6-flash`, and `gemini-3.5-flash` had usable quota.
- Evaluation runs record exact model IDs and stratified coverage in `data/results/summary.json`, pairing all models via `select_stratified_subset` interleaving `(split, chart_type)` so comparisons cover both `standard` and `hard` splits without cherry-picking.

## 8. Dedicated Hard Split (`split="hard"`, 96 Tasks)
- Added `HARD_MASTER_SEED = 20269001` generating 96 verified hard tasks (`split="hard"`) stacked cleanly on top of the existing 216 `standard` tasks (312 total) without altering existing task IDs.
- Every hard task enforces `>= 2` stacked challenges (always including `no_data_labels`), `10–13` categories or `3–5` series, multi-step questions or `misleading_title`, and tighter verified adjacent gaps (`0.04 * span` minimum).

## 9. Text-Only Leakage Remediation (`anti_leak_v2`) & Image-Required Core Headline
- Historical v1.0 evaluation revealed `46/216` tasks solved without images (detailed in `docs/LEAKAGE_ANALYSIS.md`). Existing standard tasks are retained untouched for continuity and flagged via `text_only_control`, while newly generated tasks (`split="hard"` and `/api/generate`) activate `anti_leak_v2=True` (50/50 boolean target polarity balancing, grid-aligned plausible numeric distractors, and 4 balanced `trend_direction` options).
- **Image-Required Core** accuracy is promoted to the headline accuracy metric across reports and the web dashboard, with All-Tasks accuracy reported alongside as secondary.

## 10. Color-Name Consistency Guard (`name_color_consistency`)
- `pixelproof/validation/name_color.py` rejects category or series names containing color tokens (`yellow`, `blue`, `purple`, `red`, `green`, etc.) unless neutral (e.g., metro corridors renamed from color names to `Line 1`..`Line 12` / `Rapid Loop`).
- The 18 legacy `metro_ridership` tasks were regenerated preserving seeds and `task_id`s, their stale prior predictions marked `stale=true`, and re-evaluated alongside all 312 tasks passing `100%` of the 5 deterministic checks.

## 11. Statistical Significance on Challenge Penalties
- Small sub-samples (`log_scale`, `dual_axis`) can produce noisy percentage-point differences.
- Challenge penalties compute 95% two-proportion Newcombe-Wilson confidence intervals (`newcombe_diff_ci`) on `acc_without - acc_with` and explicitly label effects `"not significant"` whenever the difference CI includes `0.0` percentage points.
