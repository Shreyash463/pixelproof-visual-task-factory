# PixelProof Mutation Testing Report

> Generated deterministically (`seed=20261206`) over verified tasks in `data/tasks/tasks.jsonl` using all five production verification gates (`render_fidelity`, `answer_recomputed`, `differential_check`, `uniqueness_and_margin`, `name_color_consistency`).

## Summary Metrics

- **Total Mutants Evaluated:** `435`
- **Mutants Killed (Caught):** `397`
- **Mutants Survived:** `38`
- **Overall Kill Rate:** **`91.26%`**

## Per-Operator Detection Results

| Operator | Category | Mutants | Killed | Survived | Kill Rate | render_fidelity | answer_recomputed | differential | uniqueness | name_color |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `shift_value` | image_or_spec | 34 | 33 | 1 | 97.1% | 33 | 33 | 0 | 0 | 0 |
| `swap_series_colors` | image_or_spec | 28 | 27 | 1 | 96.4% | 27 | 27 | 0 | 0 | 0 |
| `swap_category_labels` | image_or_spec | 34 | 0 | 34 | 0.0% | 0 | 0 | 0 | 0 | 0 |
| `drop_point_or_series` | image_or_spec | 34 | 33 | 1 | 97.1% | 33 | 33 | 0 | 0 | 0 |
| `change_pie_share` | image_or_spec | 21 | 21 | 0 | 100.0% | 21 | 21 | 0 | 0 | 0 |
| `rotate_categories` | image_or_spec | 34 | 34 | 0 | 100.0% | 34 | 34 | 0 | 0 | 0 |
| `wrong_axis_scale` | image_or_spec | 34 | 33 | 1 | 97.1% | 33 | 33 | 0 | 0 | 0 |
| `swap_task_image` | image_or_spec | 34 | 34 | 0 | 100.0% | 34 | 34 | 0 | 0 | 0 |
| `inject_color_name_conflict` | image_or_spec | 34 | 34 | 0 | 100.0% | 0 | 1 | 2 | 0 | 34 |
| `answer_off_by_one_cat` | answer | 28 | 28 | 0 | 100.0% | 0 | 28 | 28 | 0 | 0 |
| `answer_wrong_sign` | answer | 28 | 28 | 0 | 100.0% | 0 | 28 | 28 | 0 | 0 |
| `answer_wrong_rank` | answer | 24 | 24 | 0 | 100.0% | 0 | 24 | 24 | 0 | 0 |
| `answer_off_by_gt_tol` | answer | 28 | 28 | 0 | 100.0% | 0 | 28 | 28 | 0 | 0 |
| `answer_wrong_mc_letter` | answer | 28 | 28 | 0 | 100.0% | 0 | 28 | 28 | 0 | 0 |
| `answer_swap_true_false` | answer | 12 | 12 | 0 | 100.0% | 0 | 12 | 12 | 0 | 0 |

## Detections by Verification Gate

| Verification Gate | Mutants Caught | Share of Total Mutants |
| --- | ---: | ---: |
| `render_fidelity` | 215 | 49.4% |
| `answer_recomputed` | 364 | 83.7% |
| `differential_check` | 150 | 34.5% |
| `uniqueness_and_margin` | 0 | 0.0% |
| `name_color_consistency` | 34 | 7.8% |

## Kill Rate by Chart Type

| Chart Type | Mutants | Killed | Kill Rate |
| --- | ---: | ---: | ---: |
| `bar` | 95 | 85 | 89.5% |
| `grouped_bar` | 105 | 95 | 90.5% |
| `line` | 67 | 57 | 85.1% |
| `pie_donut` | 71 | 65 | 91.5% |
| `scatter` | 63 | 63 | 100.0% |
| `stacked_bar` | 34 | 32 | 94.1% |

## Honest Survivor Analysis

38 mutant(s) survived verification checks. Classification:

1. **OCR Scope Boundary (`swap_category_labels`, 34/34 survived):** `render_fidelity` recovers bars, lines, wedges, and points by slot geometry and palette color without running OCR on x-axis tick text strings, so swapping tick label text without moving plotted geometry leaves pixel-recovered values identical.
2. **Intentional `OVERLAPPING_SERIES` Exemption (`mut_0072_drop_point_or_series` on `pp_01433173`, 1 survived):** Tasks with `OVERLAPPING_SERIES` explicitly allow one series' pixels to be fully covered by a later identical curve, so omitting a series on such a task falls under the occlusion exemption.
3. **JPEG Compression Color Blur (`mut_0300`, `mut_0301`, `mut_0304` on `pp_014bc658`, 3 survived):** Under `LOW_RES_OR_JPEG_NOISE`, thin line anti-aliasing pushes `#1D4ED8`/`#EA580C` chroma past `max_dist=38.0`, triggering the JPEG line-recovery fallback.

After catching silent line-drop and pie-vs-line swaps during our first mutation run (`90.57%`), tightening `_detect_plot_box` spine continuity and `_recover_line_values` missing-series guards eliminated unoccluded line-drop and swapped-chart survivors (`91.26%` overall) while keeping `pixelproof validate` at `100.00%` across all 312 tasks.

- **`mut_0003_swap_category_labels`** (`pp_014447da`, `grouped_bar`, `comparison`): Swapped rendered PNG tick labels 'Mumbai' and 'Guwahati' without moving data. (pixel_err=0.00296)
- **`mut_0012_swap_category_labels`** (`pp_0144a4a7`, `grouped_bar`, `argmax_argmin`): Swapped rendered PNG tick labels 'Mumbai Metro' and 'Hyderabad' without moving data. (pixel_err=0.00232)
- **`mut_0021_swap_category_labels`** (`pp_013d07d6`, `bar`, `ratio_or_percent_change`): Swapped rendered PNG tick labels 'Bhiwandi Hub' and 'Ahmedabad West' without moving data. (pixel_err=0.00296)
- **`mut_0030_swap_category_labels`** (`pp_013ed7d7`, `bar`, `value_lookup`): Swapped rendered PNG tick labels 'Punjab' and 'Madhya Pradesh' without moving data. (pixel_err=0.00137)
- **`mut_0054_swap_category_labels`** (`pp_014806cb`, `bar`, `difference`): Swapped rendered PNG tick labels 'Bhiwandi Hub' and 'Kolkata North' without moving data. (pixel_err=0.00208)
- **`mut_0061_swap_category_labels`** (`pp_013f7282`, `pie_donut`, `argmax_argmin`): Swapped rendered PNG tick labels 'Bhiwandi Hub' and 'Chennai Port' without moving data. (pixel_err=0.0005)
- **`mut_0071_swap_category_labels`** (`pp_01433173`, `line`, `argmax_argmin`): Swapped rendered PNG tick labels 'Wk 01' and 'Wk 05' without moving data. (pixel_err=0.00217)
- **`mut_0072_drop_point_or_series`** (`pp_01433173`, `line`, `argmax_argmin`): Dropped series 'Tier 2 Esc' from rendered PNG. (pixel_err=0.00217)
- **`mut_0087_swap_category_labels`** (`pp_01435d26`, `bar`, `comparison`): Swapped rendered PNG tick labels 'Cardiology' and 'Trauma' without moving data. (pixel_err=0.00311)
- **`mut_0096_swap_category_labels`** (`pp_014f27e0`, `line`, `rank_k`): Swapped rendered PNG tick labels 'Jan' and 'Jun' without moving data. (pixel_err=0.00362)
- **`mut_0105_swap_category_labels`** (`pp_013d8392`, `bar`, `difference`): Swapped rendered PNG tick labels 'Cardiology' and 'General Med' without moving data. (pixel_err=0.00235)
- **`mut_0114_swap_category_labels`** (`pp_01400418`, `stacked_bar`, `comparison`): Swapped rendered PNG tick labels 'Organic Search' and 'Display Ads' without moving data. (pixel_err=0.00458)
- **`mut_0121_swap_category_labels`** (`pp_014825ba`, `pie_donut`, `share_of_total`): Swapped rendered PNG tick labels 'Punjab' and 'Andhra Pradesh' without moving data. (pixel_err=0.0018)
- **`mut_0129_swap_category_labels`** (`pp_013d94c8`, `pie_donut`, `comparison`): Swapped rendered PNG tick labels 'Groceries' and 'Pharmacy' without moving data. (pixel_err=0.0007)
- **`mut_0138_swap_category_labels`** (`pp_013e09a7`, `grouped_bar`, `rank_k`): Swapped rendered PNG tick labels 'Bhiwandi Hub' and 'Nashik' without moving data. (pixel_err=0.00374)
- **`mut_0148_swap_category_labels`** (`pp_0145f8ec`, `grouped_bar`, `argmax_argmin`): Swapped rendered PNG tick labels 'Solar PV' and 'Hydro' without moving data. (pixel_err=0.00206)
- **`mut_0158_swap_category_labels`** (`pp_01414283`, `grouped_bar`, `value_lookup`): Swapped rendered PNG tick labels 'Mumbai' and 'Jaipur' without moving data. (pixel_err=0.00207)
- **`mut_0168_swap_category_labels`** (`pp_01464155`, `grouped_bar`, `ratio_or_percent_change`): Swapped rendered PNG tick labels 'Mumbai Metro' and 'Pune' without moving data. (pixel_err=0.00381)
- **`mut_0177_swap_category_labels`** (`pp_015472e5`, `bar`, `sum_or_total`): Swapped rendered PNG tick labels 'Organic Search' and 'Partner API' without moving data. (pixel_err=0.0026)
- **`mut_0187_swap_category_labels`** (`pp_01388f33`, `grouped_bar`, `rank_k`): Swapped rendered PNG tick labels 'Mumbai Metro' and 'Kolkata' without moving data. (pixel_err=0.00466)
- **`mut_0204_swap_category_labels`** (`pp_013fb060`, `bar`, `argmax_argmin`): Swapped rendered PNG tick labels 'Cardiology' and 'General Med' without moving data. (pixel_err=0.00185)
- **`mut_0213_swap_category_labels`** (`pp_014409fc`, `bar`, `trend_direction`): Swapped rendered PNG tick labels 'Jan' and 'Jun' without moving data. (pixel_err=0.00206)
- **`mut_0221_swap_category_labels`** (`pp_013a5f4c`, `bar`, `largest_change_between_periods`): Swapped rendered PNG tick labels 'Wk 01' and 'Wk 06' without moving data. (pixel_err=0.00163)
- **`mut_0229_swap_category_labels`** (`pp_01461a60`, `bar`, `trend_direction`): Swapped rendered PNG tick labels 'Jan' and 'Dec' without moving data. (pixel_err=0.00544)
- **`mut_0236_swap_category_labels`** (`pp_013abc19`, `pie_donut`, `comparison`): Swapped rendered PNG tick labels 'Groceries' and 'Pharmacy' without moving data. (pixel_err=0.0058)
- **`mut_0245_swap_category_labels`** (`pp_013ef365`, `grouped_bar`, `comparison`): Swapped rendered PNG tick labels 'Bhiwandi Hub' and 'Vadodara' without moving data. (pixel_err=0.00207)
- **`mut_0254_swap_category_labels`** (`pp_014c6067`, `line`, `trend_direction`): Swapped rendered PNG tick labels 'Q1 FY24' and 'Q3 FY25' without moving data. (pixel_err=0.0045)
- **`mut_0271_swap_category_labels`** (`pp_01455797`, `grouped_bar`, `count_above_threshold`): Swapped rendered PNG tick labels 'Organic Search' and 'Email Digest' without moving data. (pixel_err=0.00318)
- **`mut_0285_swap_category_labels`** (`pp_01418061`, `pie_donut`, `value_lookup`): Swapped rendered PNG tick labels 'Organic Search' and 'Social Media' without moving data. (pixel_err=0.0003)
- **`mut_0295_swap_category_labels`** (`pp_01402c1c`, `stacked_bar`, `argmax_argmin`): Swapped rendered PNG tick labels 'Groceries' and 'Utilities' without moving data. (pixel_err=0.00384)
- **`mut_0300_shift_value`** (`pp_014bc658`, `line`, `difference`): Shifted series[0].values[7] in PNG from 155.00 to 133.47 (13.5% span). (pixel_err=0.00355)
- **`mut_0301_swap_series_colors`** (`pp_014bc658`, `line`, `difference`): Swapped rendered PNG colors between 'Weekday Avg' (#1D4ED8) and 'Avg Stay (Hours)' (#EA580C). (pixel_err=0.0)
- **`mut_0302_swap_category_labels`** (`pp_014bc658`, `line`, `difference`): Swapped rendered PNG tick labels 'Jan' and 'Oct' without moving data. (pixel_err=0.00355)
- **`mut_0304_wrong_axis_scale`** (`pp_014bc658`, `line`, `difference`): Rendered PNG with stretched y_max=216.0 vs spec y_max=160.0. (pixel_err=0.00355)
- **`mut_0308_swap_category_labels`** (`pp_013cc9f8`, `line`, `ratio_or_percent_change`): Swapped rendered PNG tick labels 'Jan' and 'May' without moving data. (pixel_err=0.00362)
- **`mut_0315_swap_category_labels`** (`pp_01446dd9`, `grouped_bar`, `sum_or_total`): Swapped rendered PNG tick labels 'Groceries' and 'Entertainment' without moving data. (pixel_err=0.00543)
- **`mut_0320_swap_category_labels`** (`pp_01453f52`, `pie_donut`, `argmax_argmin`): Swapped rendered PNG tick labels 'Organic Search' and 'Referral' without moving data. (pixel_err=0.0011)
- **`mut_0327_swap_category_labels`** (`pp_013d64a3`, `line`, `largest_change_between_periods`): Swapped rendered PNG tick labels '2015' and '2019' without moving data. (pixel_err=0.0029)

## Artifacts

- Raw mutant outcomes: [evidence/mutation/mutants.jsonl](../evidence/mutation/mutants.jsonl)
- Machine-readable summary: [evidence/mutation/mutation_report.json](../evidence/mutation/mutation_report.json)
- Before/After visual mutant comparisons: `evidence/mutation/examples/` (6 image pairs)
