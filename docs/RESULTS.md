# PixelProof Evaluation Results

> Generated automatically from `data/results/summary.json` at `2026-12-04T05:45:33.405085+00:00`.
> Evaluation status: **partial** | Prompt version: `v1.0`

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

## 3. Model Comparison (Headline: Image-Required Core Accuracy)

| Model | Role | Coverage | Image-Required Core (95% CI) | All Tasks (95% CI) | Standard Core | Hard Core | Avg Latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-3.1-flash-lite` | primary_full (complete) | 312/312 | **76.40%** [70.8%, 81.2%] (191/250) | 78.21% [73.3%, 82.4%] | 85.5% (148/173) | 55.8% (43/77) | 8033 ms |
| `gemini-3.5-flash-lite` | standard_split_v1 (partial) | 151/312 | **88.80%** [82.1%, 93.2%] (111/125) | 89.40% [83.5%, 93.4%] | 88.8% (111/125) | — | 11637 ms |
| `gemini-3.5-flash` | comparison_flash (partial) | 5/108 | **100.00%** [51.0%, 100.0%] (4/4) | 100.00% [56.5%, 100.0%] | 100.0% (1/1) | 100.0% (3/3) | 53422 ms |
| `gemini-3.6-flash` | comparison_flash (partial) | 8/108 | **100.00%** [56.5%, 100.0%] (5/5) | 100.00% [67.6%, 100.0%] | 100.0% (1/1) | 100.0% (4/4) | 53508 ms |
| `gemini-4-hydrogen` | comparison_flash (partial) | 12/108 | **100.00%** [67.6%, 100.0%] (8/8) | 100.00% [75.8%, 100.0%] | 100.0% (4/4) | 100.0% (4/4) | 30405 ms |

### Breakdown for `gemini-3.1-flash-lite` (312 tasks)

#### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 51/59 | 86.44% | [75.5%, 93.0%] |
| `grouped_bar` | 41/53 | 77.36% | [64.5%, 86.6%] |
| `stacked_bar` | 36/46 | 78.26% | [64.4%, 87.7%] |
| `line` | 47/60 | 78.33% | [66.4%, 86.9%] |
| `pie_donut` | 37/46 | 80.43% | [66.8%, 89.3%] |
| `scatter` | 32/48 | 66.67% | [52.5%, 78.3%] |

#### Visual Challenge Penalty Table (Newcombe 95% CI)

| Challenge | With (n) | Without (n) | Penalty (pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `no_data_labels` | 65.9% (91/138) | 87.9% (153/174) | +22.0 | [+12.7, +31.2] | significant |
| `misleading_title` | 66.7% (64/96) | 83.3% (180/216) | +16.7 | [+6.4, +27.5] | significant |
| `reference_line_threshold` | 68.8% (42/61) | 80.5% (202/251) | +11.6 | [+0.1, +24.8] | significant |
| `legend_far_from_data` | 70.3% (45/64) | 80.2% (199/248) | +9.9 | [-1.2, +22.8] | not significant |
| `truncated_y_axis` | 72.1% (31/43) | 79.2% (213/269) | +7.1 | [-5.2, +22.5] | not significant |
| `rotated_labels` | 72.9% (35/48) | 79.2% (209/264) | +6.2 | [-5.5, +20.9] | not significant |
| `similar_colors` | 73.3% (44/60) | 79.4% (200/252) | +6.0 | [-4.9, +19.2] | not significant |
| `low_res_or_jpeg_noise` | 73.6% (39/53) | 79.1% (205/259) | +5.6 | [-5.8, +19.5] | not significant |
| `dense_categories` | 75.0% (36/48) | 78.8% (208/264) | +3.8 | [-7.6, +18.3] | not significant |
| `gridline_clutter` | 76.7% (46/60) | 78.6% (198/252) | +1.9 | [-8.5, +14.9] | not significant |
| `overlapping_series` | 80.7% (25/31) | 77.9% (219/281) | -2.7 | [-14.1, +14.8] | not significant |
| `dual_axis` | 91.7% (11/12) | 77.7% (233/300) | -14.0 | [-22.5, +13.4] | not significant |
| `log_scale` | 93.3% (14/15) | 77.4% (230/297) | -15.9 | [-23.4, +7.7] | not significant |

### Breakdown for `gemini-3.5-flash-lite` (151 tasks)

#### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 32/36 | 88.89% | [74.7%, 95.6%] |
| `grouped_bar` | 25/27 | 92.59% | [76.6%, 97.9%] |
| `stacked_bar` | 24/25 | 96.00% | [80.5%, 99.3%] |
| `line` | 33/38 | 86.84% | [72.7%, 94.2%] |
| `pie_donut` | 21/25 | 84.00% | [65.3%, 93.6%] |

#### Visual Challenge Penalty Table (Newcombe 95% CI)

| Challenge | With (n) | Without (n) | Penalty (pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `reference_line_threshold` | 80.0% (20/25) | 91.3% (115/126) | +11.3 | [-1.5, +30.8] | not significant |
| `no_data_labels` | 80.8% (21/26) | 91.2% (114/125) | +10.4 | [-2.0, +29.5] | not significant |
| `overlapping_series` | 85.7% (6/7) | 89.6% (129/144) | +3.9 | [-9.3, +41.1] | not significant |
| `misleading_title` | 87.5% (21/24) | 89.8% (114/127) | +2.3 | [-8.2, +21.2] | not significant |
| `similar_colors` | 90.5% (19/21) | 89.2% (116/130) | -1.2 | [-10.7, +18.6] | not significant |
| `legend_far_from_data` | 90.9% (20/22) | 89.1% (115/129) | -1.8 | [-11.0, +17.4] | not significant |
| `rotated_labels` | 90.9% (20/22) | 89.1% (115/129) | -1.8 | [-11.0, +17.4] | not significant |
| `gridline_clutter` | 91.3% (21/23) | 89.1% (114/128) | -2.2 | [-11.3, +16.4] | not significant |
| `dense_categories` | 92.3% (24/26) | 88.8% (111/125) | -3.5 | [-12.2, +13.5] | not significant |
| `low_res_or_jpeg_noise` | 95.5% (21/22) | 88.4% (114/129) | -7.1 | [-14.7, +10.7] | not significant |
| `dual_axis` | 100.0% (5/5) | 89.0% (130/146) | -11.0 | [-17.1, +32.7] | not significant |
| `log_scale` | 100.0% (7/7) | 88.9% (128/144) | -11.1 | [-17.3, +24.6] | not significant |
| `truncated_y_axis` | 100.0% (10/10) | 88.6% (125/141) | -11.3 | [-17.6, +16.7] | not significant |

### Breakdown for `gemini-3.5-flash` (5 tasks)

#### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `grouped_bar` | 1/1 | 100.00% | [20.6%, 100.0%] |
| `stacked_bar` | 1/1 | 100.00% | [20.6%, 100.0%] |
| `scatter` | 1/1 | 100.00% | [20.6%, 100.0%] |

#### Visual Challenge Penalty Table (Newcombe 95% CI)

| Challenge | With (n) | Without (n) | Penalty (pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `no_data_labels` | 100.0% (4/4) | 100.0% (1/1) | +0.0 | [-79.3, +49.0] | not significant |
| `truncated_y_axis` | 100.0% (2/2) | 100.0% (3/3) | +0.0 | [-56.1, +65.8] | not significant |
| `dense_categories` | 100.0% (2/2) | 100.0% (3/3) | +0.0 | [-56.1, +65.8] | not significant |
| `similar_colors` | 100.0% (1/1) | 100.0% (4/4) | +0.0 | [-49.0, +79.3] | not significant |
| `gridline_clutter` | 100.0% (3/3) | 100.0% (2/2) | +0.0 | [-65.8, +56.1] | not significant |
| `low_res_or_jpeg_noise` | 100.0% (2/2) | 100.0% (3/3) | +0.0 | [-56.1, +65.8] | not significant |
| `misleading_title` | 100.0% (1/1) | 100.0% (4/4) | +0.0 | [-49.0, +79.3] | not significant |
| `reference_line_threshold` | 100.0% (1/1) | 100.0% (4/4) | +0.0 | [-49.0, +79.3] | not significant |

### Breakdown for `gemini-3.6-flash` (8 tasks)

#### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 1/1 | 100.00% | [20.6%, 100.0%] |
| `grouped_bar` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `stacked_bar` | 1/1 | 100.00% | [20.6%, 100.0%] |
| `line` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `pie_donut` | 1/1 | 100.00% | [20.6%, 100.0%] |
| `scatter` | 1/1 | 100.00% | [20.6%, 100.0%] |

#### Visual Challenge Penalty Table (Newcombe 95% CI)

| Challenge | With (n) | Without (n) | Penalty (pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `no_data_labels` | 100.0% (6/6) | 100.0% (2/2) | +0.0 | [-65.8, +39.0] | not significant |
| `truncated_y_axis` | 100.0% (3/3) | 100.0% (5/5) | +0.0 | [-43.5, +56.1] | not significant |
| `dense_categories` | 100.0% (2/2) | 100.0% (6/6) | +0.0 | [-39.0, +65.8] | not significant |
| `similar_colors` | 100.0% (2/2) | 100.0% (6/6) | +0.0 | [-39.0, +65.8] | not significant |
| `legend_far_from_data` | 100.0% (1/1) | 100.0% (7/7) | +0.0 | [-35.4, +79.3] | not significant |
| `gridline_clutter` | 100.0% (3/3) | 100.0% (5/5) | +0.0 | [-43.5, +56.1] | not significant |
| `low_res_or_jpeg_noise` | 100.0% (4/4) | 100.0% (4/4) | +0.0 | [-49.0, +49.0] | not significant |
| `misleading_title` | 100.0% (2/2) | 100.0% (6/6) | +0.0 | [-39.0, +65.8] | not significant |
| `reference_line_threshold` | 100.0% (1/1) | 100.0% (7/7) | +0.0 | [-35.4, +79.3] | not significant |

### Breakdown for `gemini-4-hydrogen` (12 tasks)

#### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `grouped_bar` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `stacked_bar` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `line` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `pie_donut` | 2/2 | 100.00% | [34.2%, 100.0%] |
| `scatter` | 2/2 | 100.00% | [34.2%, 100.0%] |

#### Visual Challenge Penalty Table (Newcombe 95% CI)

| Challenge | With (n) | Without (n) | Penalty (pp) | 95% Diff CI | Significance |
| --- | ---: | ---: | ---: | ---: | --- |
| `no_data_labels` | 100.0% (6/6) | 100.0% (6/6) | +0.0 | [-39.0, +39.0] | not significant |
| `truncated_y_axis` | 100.0% (4/4) | 100.0% (8/8) | +0.0 | [-32.4, +49.0] | not significant |
| `dense_categories` | 100.0% (3/3) | 100.0% (9/9) | +0.0 | [-29.9, +56.1] | not significant |
| `similar_colors` | 100.0% (3/3) | 100.0% (9/9) | +0.0 | [-29.9, +56.1] | not significant |
| `legend_far_from_data` | 100.0% (1/1) | 100.0% (11/11) | +0.0 | [-25.9, +79.3] | not significant |
| `gridline_clutter` | 100.0% (3/3) | 100.0% (9/9) | +0.0 | [-29.9, +56.1] | not significant |
| `low_res_or_jpeg_noise` | 100.0% (6/6) | 100.0% (6/6) | +0.0 | [-39.0, +39.0] | not significant |
| `misleading_title` | 100.0% (4/4) | 100.0% (8/8) | +0.0 | [-32.4, +49.0] | not significant |
| `reference_line_threshold` | 100.0% (1/1) | 100.0% (11/11) | +0.0 | [-25.9, +79.3] | not significant |

## 4. Top Failure Modes Across All Models

- **sum_or_total + no_data_labels** (10 failures) — Examples: `pp_013a14c5` (gemini-3.1-flash-lite), `pp_013a62af` (gemini-3.1-flash-lite), `pp_0244c928` (gemini-3.1-flash-lite), `pp_0140c6e1` (gemini-3.1-flash-lite), `pp_013bd280` (gemini-3.1-flash-lite)
- **difference + no_data_labels** (8 failures) — Examples: `pp_013b4c6d` (gemini-3.1-flash-lite), `pp_014bc658` (gemini-3.1-flash-lite), `pp_013cab0a` (gemini-3.1-flash-lite), `pp_0140edd6` (gemini-3.1-flash-lite), `pp_01429a5d` (gemini-3.1-flash-lite)
- **count_above_threshold + no_data_labels** (7 failures) — Examples: `pp_013a89a4` (gemini-3.1-flash-lite), `pp_0159f7e8` (gemini-3.1-flash-lite), `pp_01b6e417` (gemini-3.1-flash-lite), `pp_013e309c` (gemini-3.1-flash-lite), `pp_015eaf93` (gemini-3.1-flash-lite)
- **rank_k + no_data_labels** (7 failures) — Examples: `pp_013a7e3b` (gemini-3.1-flash-lite), `pp_0139e390` (gemini-3.1-flash-lite), `pp_013e09a7` (gemini-3.1-flash-lite), `pp_013f1a5a` (gemini-3.1-flash-lite), `pp_013fdd23` (gemini-3.1-flash-lite)
- **comparison + no_data_labels** (4 failures) — Examples: `pp_01486d4a` (gemini-3.1-flash-lite), `pp_013da281` (gemini-3.1-flash-lite), `pp_0141b09f` (gemini-3.1-flash-lite), `pp_013da281` (gemini-3.5-flash-lite)

## 5. Where Models Disagree (16 documented tasks)

- `pp_01486d4a` (hard, scatter / comparison) — Ref: `True` | `gemini-3.1-flash-lite`: `False` (FAIL), `gemini-3.5-flash`: `True` (PASS), `gemini-3.6-flash`: `True` (PASS), `gemini-4-hydrogen`: `True` (PASS)
- `pp_0138dd1d` (hard, line / ratio_or_percent_change) — Ref: `7.69` | `gemini-3.1-flash-lite`: `12.0` (FAIL), `gemini-3.6-flash`: `7.69` (PASS), `gemini-4-hydrogen`: `7.69` (PASS)
- `pp_01390412` (hard, pie_donut / share_of_total) — Ref: `C` | `gemini-3.1-flash-lite`: `A` (FAIL), `gemini-3.6-flash`: `C` (PASS), `gemini-4-hydrogen`: `C` (PASS)
- `pp_0146018d` (standard, bar / rank_k) — Ref: `Odisha` | `gemini-3.1-flash-lite`: `Maharashtra` (FAIL), `gemini-3.5-flash`: `Odisha` (PASS), `gemini-4-hydrogen`: `Odisha` (PASS)
- `pp_013a027f` (standard, line / count_above_threshold) — Ref: `B` | `gemini-3.1-flash-lite`: `C` (FAIL), `gemini-3.5-flash-lite`: `B` (PASS)
- `pp_013cc9f8` (standard, line / ratio_or_percent_change) — Ref: `-35.29` | `gemini-3.1-flash-lite`: `-35.29` (PASS), `gemini-3.5-flash-lite`: `-42.11` (FAIL)
- `pp_013e7b0a` (standard, grouped_bar / count_above_threshold) — Ref: `C` | `gemini-3.1-flash-lite`: `C` (PASS), `gemini-3.5-flash-lite`: `B` (FAIL)
- `pp_013f5393` (standard, line / difference) — Ref: `C` | `gemini-3.1-flash-lite`: `D` (FAIL), `gemini-3.5-flash-lite`: `C` (PASS)
- `pp_01418061` (standard, pie_donut / value_lookup) — Ref: `15.0` | `gemini-3.1-flash-lite`: `15.0` (PASS), `gemini-3.5-flash-lite`: `12.8` (FAIL)
- `pp_0141dd2e` (standard, bar / largest_change_between_periods) — Ref: `Apr to May` | `gemini-3.1-flash-lite`: `Apr to May` (PASS), `gemini-3.5-flash-lite`: `May to Jun` (FAIL)
