# PixelProof Evaluation Results

> Generated automatically from `data/results/summary.json` at `2026-12-03T17:42:01.165635+00:00`.
> Evaluation status: **partial** | Prompt version: `v1.0`

## 1. Dataset & Independent Validation Summary

- **Total accepted tasks:** 216 (attempted: 216, dropped: 0, drop rate: 0.00%)
- **Tasks with ≥1 visual challenge:** 167 (77.3%)
- **Pixel-verified tasks:** 216 / 216 (construction-verified: 0)
- **Pixel recovery error:** mean `0.322%`, max `1.386%` (threshold: `1.500%`)

### Verification Pass Rates

| Check | Pass Rate |
| --- | ---: |
| `render_fidelity` | 100.00% |
| `answer_recomputed` | 100.00% |
| `differential_check` | 100.00% |
| `uniqueness_and_margin` | 100.00% |
| `all_deterministic` | 100.00% |

## 2. Text-Only Control Baseline

- **Text-only covered:** 216 / 216 tasks
- **Text-only accuracy:** 21.30% (95% Wilson CI: [16.36%, 27.23%])
- **Expected random-chance baseline (MC + Boolean):** 11.00%
- **Image-required core tasks (not solved text-only):** 170 / 216

## 3. Model Comparison

| Model | Role | Coverage | Overall Acc (95% CI) | Image-Required Core Acc | Parse Failures | Avg Latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `gemini-3.5-flash-lite` | primary (complete) | 216/216 | 85.65% [80.3%, 89.7%] | 85.29% (145/170) | 0 | 11596 ms |

### Breakdown for `gemini-3.5-flash-lite` (216 tasks)

#### By Chart Type

| Chart Type | Correct / Total | Accuracy | 95% CI |
| --- | ---: | ---: | ---: |
| `bar` | 37/43 | 86.05% | [72.7%, 93.4%] |
| `grouped_bar` | 33/37 | 89.19% | [75.3%, 95.7%] |
| `stacked_bar` | 29/30 | 96.67% | [83.3%, 99.4%] |
| `line` | 36/44 | 81.82% | [68.0%, 90.5%] |
| `pie_donut` | 26/30 | 86.67% | [70.3%, 94.7%] |
| `scatter` | 24/32 | 75.00% | [57.9%, 86.8%] |

#### Visual Challenge Penalty Table

| Challenge | With Challenge | Without Challenge | Penalty (pp) |
| --- | ---: | ---: | ---: |
| `reference_line_threshold` | 75.0% (27/36) | 87.8% (158/180) | +12.8 |
| `no_data_labels` | 82.9% (34/41) | 86.3% (151/175) | +3.4 |
| `dual_axis` | 83.3% (5/6) | 85.7% (180/210) | +2.4 |
| `misleading_title` | 83.8% (31/37) | 86.0% (154/179) | +2.2 |
| `overlapping_series` | 84.2% (16/19) | 85.8% (169/197) | +1.6 |
| `similar_colors` | 84.4% (27/32) | 85.9% (158/184) | +1.5 |
| `truncated_y_axis` | 85.7% (18/21) | 85.6% (167/195) | -0.1 |
| `dense_categories` | 86.2% (25/29) | 85.6% (160/187) | -0.7 |
| `rotated_labels` | 87.0% (20/23) | 85.5% (165/193) | -1.5 |
| `gridline_clutter` | 90.0% (27/30) | 85.0% (158/186) | -5.0 |
| `legend_far_from_data` | 90.9% (30/33) | 84.7% (155/183) | -6.2 |
| `low_res_or_jpeg_noise` | 96.5% (28/29) | 84.0% (157/187) | -12.6 |
| `log_scale` | 100.0% (8/8) | 85.1% (177/208) | -14.9 |

#### Top Failure Modes

- **rank_k + dense_categories** (2 failures) — Examples: `pp_0146018d`, `pp_013797d3`
- **sum_or_total (scatter)** (2 failures) — Examples: `pp_013967d4`, `pp_0148df54`
- **count_above_threshold + rotated_labels** (2 failures) — Examples: `pp_01488b28`, `pp_013e7b0a`
- **largest_change_between_periods (bar)** (2 failures) — Examples: `pp_0141dd2e`, `pp_01472e42`
- **sum_or_total + similar_colors** (1 failures) — Examples: `pp_013929f6`
