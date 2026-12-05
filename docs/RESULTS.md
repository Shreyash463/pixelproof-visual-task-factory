# PixelProof Evaluation Results

> Generated automatically from `data/results/summary.json` at `2026-12-05T17:48:00.230848+00:00`.
> Status: **Both compared models (gemini-3.1-flash-lite, gemini-3.5-flash-lite) complete on all 312 tasks; 3 probe runs (< 30 tasks) hit free-tier quota.** | Prompt version: `v1.0`

## 1. Dataset & Independent Verification Summary

- **Total accepted tasks:** 312 (standard: 216, hard: 96)
- **Tasks with ≥1 visual challenge:** 263 (84.3%)
- **Pixel-verified tasks:** 312 / 312 (construction-verified: 0)
- **Pixel recovery error:** mean `0.339%`, max `1.467%` (threshold: `1.500%`)

### Verification Pass Rates

| Check | Pass Rate |
| --- | ---: |
| `render_fidelity` | 100.00% |
| `answer_recomputed` | 100.00% |
| `differential_check` | 100.00% |
| `uniqueness_and_margin` | 100.00% |
| `name_color_consistency` | 100.00% |
| `all_deterministic` | 100.00% |

## 2. Text-Only Control Baseline

- **Text-only covered:** 312 / 312 tasks
- **Text-only accuracy:** 19.87% (95% Wilson CI: [15.82%, 24.65%])
- **Expected random-chance baseline (MC + Boolean):** 11.22%
- **Image-required core tasks (not solved text-only):** 250 / 312
  - `standard` split: 19.91% text-only (43/216 leaked, image-required core: 173/216)
  - `hard` split: 19.79% text-only (19/96 leaked, image-required core: 77/96)

## 3. Compared Models (`n >= 30`, Headline: Image-Required Core Accuracy)

> Unpaired percentages below cover different task subsets whenever coverage differs; see **Paired Comparison** below for exact matched-task comparisons.

| Model | Coverage | Image-Required Core (95% CI) | All Tasks (95% CI) | Standard Core | Hard Core | Avg Latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-3.1-flash-lite` | 312/312 | **76.40%** [70.8%, 81.2%] (191/250) | 78.21% [73.3%, 82.4%] | 85.5% (148/173) | 55.8% (43/77) | 8033 ms |
| `gemini-3.5-flash-lite` | 312/312 | **74.80%** [69.1%, 79.8%] (187/250) | 75.64% [70.6%, 80.1%] | 83.8% (145/173) | 54.5% (42/77) | 9917 ms |

### Probe Runs (Too Few Tasks to Compare: `< 30` tasks)

| Model | Tasks Covered | Accuracy | Avg Latency | Note |
| --- | ---: | ---: | ---: | --- |
| `gemini-4-hydrogen` | 12 | n/a (n = 12) | 30405 ms | Free-tier quota cap reached; too small for statistical ranking |
| `gemini-3.6-flash` | 8 | n/a (n = 8) | 53508 ms | Free-tier quota cap reached; too small for statistical ranking |
| `gemini-3.5-flash` | 5 | n/a (n = 5) | 53422 ms | Free-tier quota cap reached; too small for statistical ranking |

## 4. Paired Model Comparison (Same Tasks, Image-Required Core)

### `gemini-3.1-flash-lite` vs `gemini-3.5-flash-lite` (250 shared core tasks; 312 shared total)
- Method: Newcombe Method 10 paired 95% CI + exact two-sided McNemar test
- **Image-Required Core on identical 250 tasks:** `gemini-3.1-flash-lite` = **76.40%** (191/250) vs `gemini-3.5-flash-lite` = **74.80%** (187/250)
- **Paired difference (A - B):** `+1.60 pp` (95% Newcombe paired CI `[-2.58, +5.79] pp`, McNemar exact *p* = `0.5716`)
- **2×2 Agreement table:** both right = `175`, only `gemini-3.1-flash-lite` right = `16`, only `gemini-3.5-flash-lite` right = `12`, both wrong = `47`

## Breakdown for `gemini-3.1-flash-lite` (312 tasks)

### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 51/59 | 86.44% | [75.5%, 93.0%] |
| `grouped_bar` | 41/53 | 77.36% | [64.5%, 86.6%] |
| `stacked_bar` | 36/46 | 78.26% | [64.4%, 87.7%] |
| `line` | 47/60 | 78.33% | [66.4%, 86.9%] |
| `pie_donut` | 37/46 | 80.43% | [66.8%, 89.3%] |
| `scatter` | 32/48 | 66.67% | [52.5%, 78.3%] |

### Within-Standard Split Single-Challenge Effects (Sign: `with - without`; negative = worse)

| Challenge | With (n) | Without (n) | Delta (with - without, pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `reference_line_threshold` | 78.4% (29/37) | 88.3% (158/179) | -9.9 | [-26.0, +1.7] | not significant |
| `misleading_title` | 80.6% (29/36) | 87.8% (158/180) | -7.2 | [-23.3, +4.0] | not significant |
| `no_data_labels` | 81.0% (34/42) | 87.9% (153/174) | -7.0 | [-21.8, +3.7] | not significant |
| `dense_categories` | 86.2% (25/29) | 86.6% (162/187) | -0.4 | [-17.7, +9.6] | not significant |
| `gridline_clutter` | 86.7% (26/30) | 86.6% (161/186) | +0.1 | [-16.8, +9.9] | not significant |
| `similar_colors` | 87.5% (28/32) | 86.4% (159/184) | +1.1 | [-15.0, +10.5] | not significant |
| `overlapping_series` | 89.5% (17/19) | 86.3% (170/197) | +3.2 | [-18.1, +12.6] | not significant |
| `rotated_labels` | 91.3% (21/23) | 86.0% (166/193) | +5.3 | [-13.3, +13.7] | not significant |
| `legend_far_from_data` | 91.2% (31/34) | 85.7% (156/182) | +5.5 | [-9.3, +13.7] | not significant |
| `truncated_y_axis` | 95.2% (20/21) | 85.6% (167/195) | +9.6 | [-8.8, +16.4] | not significant |
| `low_res_or_jpeg_noise` | 96.3% (26/27) | 85.2% (161/189) | +11.1 | [-4.1, +17.6] | not significant |
| `dual_axis` | 100.0% (6/6) | 86.2% (181/210) | +13.8 | [-25.4, +19.1] | not significant |
| `log_scale` | 100.0% (8/8) | 86.1% (179/208) | +13.9 | [-18.8, +19.3] | not significant |

## Breakdown for `gemini-3.5-flash-lite` (312 tasks)

### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 48/59 | 81.36% | [69.6%, 89.3%] |
| `grouped_bar` | 40/53 | 75.47% | [62.4%, 85.1%] |
| `stacked_bar` | 37/46 | 80.43% | [66.8%, 89.3%] |
| `line` | 49/60 | 81.67% | [70.1%, 89.4%] |
| `pie_donut` | 33/46 | 71.74% | [57.5%, 82.7%] |
| `scatter` | 29/48 | 60.42% | [46.3%, 73.0%] |

### Within-Standard Split Single-Challenge Effects (Sign: `with - without`; negative = worse)

| Challenge | With (n) | Without (n) | Delta (with - without, pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `reference_line_threshold` | 70.3% (26/37) | 87.2% (156/179) | -16.9 | [-33.5, -3.4] | significant |
| `misleading_title` | 80.6% (29/36) | 85.0% (153/180) | -4.4 | [-20.7, +6.9] | not significant |
| `no_data_labels` | 81.0% (34/42) | 85.1% (148/174) | -4.1 | [-19.1, +6.8] | not significant |
| `dual_axis` | 83.3% (5/6) | 84.3% (177/210) | -0.9 | [-40.9, +13.8] | not significant |
| `similar_colors` | 84.4% (27/32) | 84.2% (155/184) | +0.1 | [-16.6, +10.7] | not significant |
| `rotated_labels` | 87.0% (20/23) | 83.9% (162/193) | +3.0 | [-16.6, +13.3] | not significant |
| `overlapping_series` | 89.5% (17/19) | 83.8% (165/197) | +5.7 | [-15.6, +15.3] | not significant |
| `dense_categories` | 89.7% (26/29) | 83.4% (156/187) | +6.2 | [-10.5, +15.3] | not significant |
| `gridline_clutter` | 90.0% (27/30) | 83.3% (155/186) | +6.7 | [-9.6, +15.6] | not significant |
| `truncated_y_axis` | 90.5% (19/21) | 83.6% (163/195) | +6.9 | [-13.0, +15.9] | not significant |
| `legend_far_from_data` | 91.2% (31/34) | 83.0% (151/182) | +8.2 | [-6.7, +16.6] | not significant |
| `low_res_or_jpeg_noise` | 92.6% (25/27) | 83.1% (157/189) | +9.5 | [-7.1, +17.6] | not significant |
| `log_scale` | 100.0% (8/8) | 83.7% (174/208) | +16.4 | [-16.4, +22.0] | not significant |

## 5. Top Failure Modes Across All Models

- **sum_or_total + no_data_labels** (20 failures) — Examples: `pp_013a14c5` (gemini-3.1-flash-lite), `pp_013a62af` (gemini-3.1-flash-lite), `pp_0244c928` (gemini-3.1-flash-lite), `pp_0140c6e1` (gemini-3.1-flash-lite), `pp_013bd280` (gemini-3.1-flash-lite)
- **count_above_threshold + no_data_labels** (16 failures) — Examples: `pp_013a89a4` (gemini-3.1-flash-lite), `pp_0159f7e8` (gemini-3.1-flash-lite), `pp_01b6e417` (gemini-3.1-flash-lite), `pp_013e309c` (gemini-3.1-flash-lite), `pp_015eaf93` (gemini-3.1-flash-lite)
- **difference + no_data_labels** (16 failures) — Examples: `pp_013b4c6d` (gemini-3.1-flash-lite), `pp_014bc658` (gemini-3.1-flash-lite), `pp_013cab0a` (gemini-3.1-flash-lite), `pp_0140edd6` (gemini-3.1-flash-lite), `pp_01429a5d` (gemini-3.1-flash-lite)
- **rank_k + no_data_labels** (13 failures) — Examples: `pp_013a7e3b` (gemini-3.1-flash-lite), `pp_0139e390` (gemini-3.1-flash-lite), `pp_013e09a7` (gemini-3.1-flash-lite), `pp_013f1a5a` (gemini-3.1-flash-lite), `pp_013fdd23` (gemini-3.1-flash-lite)
- **comparison + no_data_labels** (7 failures) — Examples: `pp_01486d4a` (gemini-3.1-flash-lite), `pp_013da281` (gemini-3.1-flash-lite), `pp_0141b09f` (gemini-3.1-flash-lite), `pp_013da281` (gemini-3.5-flash-lite), `pp_01486d4a` (gemini-3.5-flash-lite)

## 6. Where Models Disagree (24 documented tasks)

- `pp_01388f33` (hard, grouped_bar / rank_k) — Ref: `Bengaluru` | `gemini-3.1-flash-lite`: `Bengaluru` (PASS), `gemini-3.5-flash-lite`: `Delhi NCR` (FAIL), `gemini-3.5-flash`: `Bengaluru` (PASS), `gemini-3.6-flash`: `Bengaluru` (PASS), `gemini-4-hydrogen`: `Bengaluru` (PASS)
- `pp_01486d4a` (hard, scatter / comparison) — Ref: `True` | `gemini-3.1-flash-lite`: `False` (FAIL), `gemini-3.5-flash-lite`: `False` (FAIL), `gemini-3.5-flash`: `True` (PASS), `gemini-3.6-flash`: `True` (PASS), `gemini-4-hydrogen`: `True` (PASS)
- `pp_0138dd1d` (hard, line / ratio_or_percent_change) — Ref: `7.69` | `gemini-3.1-flash-lite`: `12.0` (FAIL), `gemini-3.5-flash-lite`: `12.0` (FAIL), `gemini-3.6-flash`: `7.69` (PASS), `gemini-4-hydrogen`: `7.69` (PASS)
- `pp_01390412` (hard, pie_donut / share_of_total) — Ref: `C (32%)` | `gemini-3.1-flash-lite`: `A (25%)` (FAIL), `gemini-3.5-flash-lite`: `C (32%)` (PASS), `gemini-3.6-flash`: `C (32%)` (PASS), `gemini-4-hydrogen`: `C (32%)` (PASS)
- `pp_0146018d` (standard, bar / rank_k) — Ref: `Odisha` | `gemini-3.1-flash-lite`: `Maharashtra` (FAIL), `gemini-3.5-flash-lite`: `Maharashtra` (FAIL), `gemini-3.5-flash`: `Odisha` (PASS), `gemini-4-hydrogen`: `Odisha` (PASS)
- `pp_0139c6db` (hard, line / difference) — Ref: `120.0` | `gemini-3.1-flash-lite`: `120.0` (PASS), `gemini-3.5-flash-lite`: `60.0` (FAIL)
- `pp_013bc14c` (hard, pie_donut / difference) — Ref: `4.0` | `gemini-3.1-flash-lite`: `3.0` (PASS), `gemini-3.5-flash-lite`: `0.3` (FAIL)
- `pp_013cf8f4` (hard, bar / count_above_threshold) — Ref: `A (2)` | `gemini-3.1-flash-lite`: `A (2)` (PASS), `gemini-3.5-flash-lite`: `C (3)` (FAIL)
- `pp_013d6dd3` (hard, line / difference) — Ref: `180.0` | `gemini-3.1-flash-lite`: `180.0` (PASS), `gemini-3.5-flash-lite`: `150.0` (FAIL)
- `pp_013e09a7` (hard, grouped_bar / rank_k) — Ref: `Pune Chakan` | `gemini-3.1-flash-lite`: `Lucknow Hub` (FAIL), `gemini-3.5-flash-lite`: `Pune Chakan` (PASS)
