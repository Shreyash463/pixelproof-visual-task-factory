# PixelProof Technical Report — Innodata AI Hackathon 2026 (Track 2: Visual Task Factory)

> Every quantitative claim below traces directly to [`data/results/summary.json`](file:///c:/Visual%20task%20Factory/data/results/summary.json) and [`data/exports/validation_report.json`](file:///c:/Visual%20task%20Factory/data/exports/validation_report.json).

## 1. Application Domain & Why Errors Matter

PixelProof targets **AI analyst copilots and automated enterprise reporting** across financial reporting (quarterly revenue in INR Crore, UPI merchant volume), healthcare operations (hospital ward bed occupancy), energy and grid management (electricity generation in MU), agriculture (state crop yield in kg/ha), meteorology (monsoon rainfall in mm), digital analytics, retail fulfillment, and urban metro transit.

In production reporting workflows, charts—not raw CSVs—are often embedded in executive decks, regulatory filings, and clinical briefings. When a multimodal model misreads a truncated y-axis, confuses a secondary axis scale, miscounts points relative to a threshold target line, or defers to a misleading headline instead of the plotted bars, the failure is **silent**: the model emits fluent prose citing a plausible-looking number that becomes a wrong budget allocation, a mis-staffed clinical ward, or an inaccurate compliance filing.

## 2. Image Family & How Synthetic Examples Represent Real Visual Challenges

The benchmark spans **6 chart families** (`216` total tasks, `1000x640` PNG, average `20.7 KB`):
- `bar` (`43`), `grouped_bar` (`37`), `stacked_bar` (`30`), `line` (`44`), `pie_donut` (`30`), `scatter` (`32`).

To mirror real-world reporting hazards, **167 of 216 tasks (`77.31%`)** activate one or more of **13 composable visual challenges**:
- `no_data_labels` (`41`): forces axis/grid reading instead of OCR of printed bar numbers.
- `misleading_title` (`37`): injects an executive callout banner contradicting the plotted data to test visual grounding against text priors.
- `reference_line_threshold` (`36`): adds a dashed target line used for threshold counting.
- `legend_far_from_data` (`33`): moves the legend outside below the x-axis.
- `similar_colors` (`32`): switches series to closely spaced corporate blue shades.
- `gridline_clutter` (`30`), `dense_categories` (`29`, 12–13 categories), `low_res_or_jpeg_noise` (`29`, 52% downscale + JPEG Q=38 compression), `rotated_labels` (`23`, 45° tick rotation), `truncated_y_axis` (`21`, non-zero baseline), `overlapping_series` (`19`), `log_scale` (`8`), and `dual_axis` (`6`, `twinx()` right axis).

## 3. Automated Generation Approach

A Pydantic `ChartSpec` (`pixelproof/models.py`) is the single source of truth. Starting from a deterministic master seed (`20260401`), `build_stratified_plan` stratifies across every valid `(chart_type, question_type, difficulty)` cell:
1. Values are snapped to visible minor gridline steps with guaranteed separation (`>= 3.5%` of axis span; pie slices `>= 4.5%` with `>= 3.2pp` pairwise gaps; no ties for extrema or rank queries).
2. `matplotlib` (`Agg` backend, fixed `DejaVu Sans`, fixed DPI) renders the PNG purely from `ChartSpec`.
3. `compute_spec_hash` records a canonical SHA-256 hash so regeneration from the same seed is byte-deterministic for `ChartSpec` and pixel-identical for PNGs.
4. No LLM is ever involved in chart synthesis, question generation, or reference answer computation.

## 4. How Reference Answers Are Established

`compute_answer(spec, question_type)` (`pixelproof/questions/answers.py`) is a pure function taking only `ChartSpec`. It derives deterministic query targets from `spec.seed` (`derive_query_plan`), computes the exact numeric, boolean, categorical, or A–D multiple-choice answer plus a human-readable step-by-step `rationale`, and assigns numeric tolerance as `max(0.5 * minor_grid_step, 0.01 * axis_span)` (with `0.0` exact integer tolerance for `count_above_threshold`, `2.0pp` for percent change, and `1.5pp` for pie shares). Task difficulty (`easy`: 37, `medium`: 81, `hard`: 98) follows `complexity = reasoning_steps + len(active_challenges)`.

## 5. Independent Verification (All Five Checks)

To establish truth independently of both the evaluated models and the primary generator code path, every task records five checks:

1. **`render_fidelity` (Zero-ML Pixel Reader, `100.00%` pass, `216/216` pixel-verified):** `verify_render_fidelity` (`pixelproof/validation/render_fidelity.py`) loads the saved PNG with Pillow/NumPy, locates the `#1F2937` plot spine box directly from RGB pixels, masks bars, line markers, pie wedges, and scatter connected components by nearest palette color, and recovers plotted values from pixel coordinates. Measured error across all `216` tasks: **mean `0.322%`**, **max `1.386%`** (strictly below the `1.500%` limit).
2. **`answer_recomputed` (`100.00%` pass):** `compute_answer` is executed on the *pixel-recovered* `ChartSpec` and verified to match the primary reference answer within tolerance.
3. **`differential_check` (`100.00%` pass):** A completely separate answer implementation (`pixelproof/validation/differential.py`) cross-checks the primary solver on every task.
4. **`uniqueness_and_margin` (`100.00%` pass):** Enforces zero ties on rank/extrema/period-change tasks, 4 unique multiple-choice options, and minimum separation margins.
5. **`text_only_control` (`216/216` evaluated):** Evaluates `gemini-3.5-flash-lite` on question + choices *without* the image (`21.30%` accuracy vs `11.00%` random-guessing baseline across 65 MC + 15 Boolean + 136 open items). Tasks solved without the image (`46`) are flagged so headline metrics are reported both overall and on the **`170`-task image-required core**.

## 6. Evaluation Setup

- **Models:** Discovered dynamically via `client.models.list()` (`discover_models` in `pixelproof/evaluation/adapters/gemini.py`), selecting `gemini-3.5-flash-lite` (PRIMARY) and `gemini-3.8-flash` (SECONDARY).
- **Prompt & Decoding:** Fixed versioned prompt `v1.0` (`pixelproof/evaluation/prompts.py`), `temperature=0.0`, `response_mime_type="application/json"`.
- **Quota & Resumability:** Free-tier `12 RPM` token-bucket limiter with jittered backoff and append-only JSONL checkpoints (`data/results/{model}.jsonl`).
- **Coverage:** `gemini-3.5-flash-lite` completed **216 / 216** text-only and **216 / 216** vision tasks (`status: complete`). `gemini-3.8-flash` covered **0 / 40** (`status: partial`) due to upstream `503 UNAVAILABLE` / `504 DEADLINE_EXCEEDED` and free-tier `429 RESOURCE_EXHAUSTED` daily quota exhaustion.

## 7. Quantitative Results (Wilson 95% Confidence Intervals)

| Metric (`gemini-3.5-flash-lite`, `n=216`) | Correct / Total | Accuracy | 95% Wilson CI |
| --- | ---: | ---: | --- |
| Text-Only Control Baseline | 46 / 216 | 21.30% | [16.36%, 27.23%] |
| **Vision — All Tasks** | **185 / 216** | **85.65%** | **[80.35%, 89.70%]** |
| **Vision — Image-Required Core** | **145 / 170** | **85.29%** | **[79.19%, 89.84%]** |
| Difficulty: `easy` | 36 / 37 | 97.30% | [86.18%, 99.52%] |
| Difficulty: `medium` | 68 / 81 | 83.95% | [74.45%, 90.37%] |
| Difficulty: `hard` | 81 / 98 | 82.65% | [73.96%, 88.88%] |

Parse failures: **0 / 216** in vision mode (`22 / 216` in text-only mode). Mean vision latency: **11,596 ms**.

## 8. Strengths & Weaknesses (With Concrete Task Examples)

### Top Strengths
1. **Extrema & Pairwise Arithmetic:** `100.0%` on `argmax_argmin` (`33/33`), `100.0%` on `difference` (`23/23`), and `96.88%` on `comparison` (`31/32`).
2. **Stacked & Grouped Bar Reading:** `96.67%` on `stacked_bar` (`29/30`) and `89.19%` on `grouped_bar` (`33/37`).
3. **Structured JSON Compliance & Resilience to Scale/Noise:** `0` parse failures, `100.0%` on `log_scale` (`8/8`), and `96.55%` on `low_res_or_jpeg_noise` (`28/29`).

### Top Weaknesses & Concrete Failures
1. **Threshold & Reference-Line Counting (`reference_line_threshold`: `-12.78pp` penalty, `75.00%` vs `87.78%`; `count_above_threshold`: `64.71%`):** In `pp_01488b28` (line chart with `rotated_labels`, `similar_colors`, and `reference_line_threshold`), the model counted `2` points above `560 mm` when only `1` exceeded it. In `pp_013e7b0a` (grouped bar), it selected option `B` instead of `C`.
2. **Dense Ranking (`rank_k`: `61.11%`, `11/18`):** In `pp_0146018d` (`bar`, `dense_categories`), the model answered `"Maharashtra"` instead of `"Odisha"` for the third-highest value. In `pp_013797d3` (`line`, `dense_categories` + `overlapping_series`), it answered `"Q1 FY26"` instead of `"Q4 FY24"`.
3. **Scatter Point Enumeration & Multi-Step Aggregation (`scatter`: `75.00%`; `sum_or_total`: `73.91%`):** In `pp_0148df54` (`scatter`), the model counted `12` total points instead of `16`. In `pp_013929f6` (`line`, `similar_colors`), it summed `5400` instead of `8400` kg/ha due to series confusion.

## 9. Threats to Validity & Honest Limitations

- **Synthetic-to-Real Gap:** `matplotlib` Agg charts have cleaner typography and spine geometry than scanned PDFs or heterogeneous BI dashboards.
- **Secondary Model Coverage:** Free-tier Flash quota (`429`) and upstream demand (`503`/`504`) prevented completing `gemini-3.8-flash` (`0/40` valid completions), leaving cross-model comparison pending quota reset.
- **Text-Only Above Chance (`21.30%` vs `11.00%`):** Because some `trend_direction` or multiple-choice distractors share structural cues, splitting out the `170`-task image-required core is essential to prevent overestimating visual capability.

## 10. Future Work

1. Resume `gemini-3.8-flash` and evaluate `gemini-4-hydrogen` / `gemini-4-carbon` on the same frozen `216`-task corpus.
2. Add multi-panel executive dashboard layouts and horizontal bar / area charts with pixel-verified bounding boxes.
3. Pair synthetic challenges with real public-sector PDF chart crops audited via human verification.
