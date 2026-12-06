# PixelProof Task Variation Strategy & Real Corpus Distributions

> Every count and proportion below is computed directly from `data/tasks/tasks.jsonl` (`312` verified tasks: `216` standard + `96` hard).

---

## 1. Combinatorial Variation Axes

PixelProof avoids monotonous benchmarks by sampling deterministically (`master_seed=20260401` for `standard`, `master_seed=20269001` for `hard`) across five orthogonal variation dimensions:

1. **6 Chart Families:** `bar`, `grouped_bar`, `stacked_bar`, `line`, `pie_donut`, `scatter`
2. **11 Question Types:** `value_lookup`, `comparison`, `argmax_argmin`, `rank_k`, `difference`, `ratio_or_percent_change`, `sum_or_total`, `trend_direction`, `largest_change_between_periods`, `count_above_threshold`, `share_of_total`
3. **13 Visual Challenges (`84.3%` tasks with `>= 1` challenge; `263 / 312`):** `no_data_labels`, `misleading_title`, `legend_far_from_data`, `reference_line_threshold`, `gridline_clutter`, `similar_colors`, `low_res_or_jpeg_noise`, `dense_categories`, `rotated_labels`, `truncated_y_axis`, `overlapping_series`, `log_scale`, `dual_axis`
4. **3 Difficulty Tiers:** `easy` (`37`), `medium` (`81`), `hard` (`194`, combining standard hard tasks + all `96` stacked hard-split tasks)
5. **10 Realistic Domain Themes (including Indian & operational contexts):** regional INR revenue, UPI merchant payments, Kharif crop yield by state, monsoon rainfall, hospital bed occupancy, electricity generation, metro ridership (`Line 1`..`Line 12`), warehouse shrink, support tickets, web acquisition channels.

---

## 2. Actual Distributions Across the 312-Task Corpus

### By Split & Difficulty
- **Split:** `standard`: **`216`** (`69.2%`), `hard`: **`96`** (`30.8%`)
- **Difficulty:** `easy`: **`37`** (`11.9%`), `medium`: **`81`** (`26.0%`), `hard`: **`194`** (`62.2%`)

### By Chart Type
| Chart Type | Count | Share |
| --- | ---: | ---: |
| `line` | 60 | 19.2% |
| `bar` | 59 | 18.9% |
| `grouped_bar` | 53 | 17.0% |
| `scatter` | 48 | 15.4% |
| `pie_donut` | 46 | 14.7% |
| `stacked_bar` | 46 | 14.7% |

### By Question Type
| Question Type | Count | Share |
| --- | ---: | ---: |
| `comparison` | 55 | 17.6% |
| `sum_or_total` | 41 | 13.1% |
| `difference` | 39 | 12.5% |
| `argmax_argmin` | 33 | 10.6% |
| `value_lookup` | 31 | 9.9% |
| `count_above_threshold` | 30 | 9.6% |
| `rank_k` | 27 | 8.7% |
| `trend_direction` | 22 | 7.1% |
| `ratio_or_percent_change` | 16 | 5.1% |
| `largest_change_between_periods` | 11 | 3.5% |
| `share_of_total` | 7 | 2.2% |

### By Domain Theme (`theme_id`)
| Theme ID | Count |
| --- | ---: |
| `upi_transactions` | 38 |
| `web_sessions_channel` | 37 |
| `inr_revenue_region` | 32 |
| `electricity_generation` | 31 |
| `hospital_bed_occupancy` | 30 |
| `metro_ridership` | 30 |
| `rainfall_city` | 29 |
| `retail_inventory_shrink` | 29 |
| `crop_yield_state` | 28 |
| `support_tickets_category` | 28 |

### Visual Challenge Frequency & Stacking Depth
- **Active Challenge Occurrences:** `no_data_labels` (`138`), `misleading_title` (`96`), `legend_far_from_data` (`64`), `reference_line_threshold` (`61`), `gridline_clutter` (`60`), `similar_colors` (`60`), `low_res_or_jpeg_noise` (`53`), `dense_categories` (`48`), `rotated_labels` (`48`), `truncated_y_axis` (`43`), `overlapping_series` (`31`), `log_scale` (`15`), `dual_axis` (`12`).
- **Concurrent Challenges per Task:** `0`: `49`, `1`: `49`, `2`: `70`, `3`: `58`, `4`: `65`, `5`: `20`, `6`: `1`. *(Every `hard`-split task stacks `>= 2` challenges and forces `no_data_labels`.)*

---

## 3. Near-Duplicate Avoidance & Quality Guards

1. **Stratified Rotating Slots (`build_stratified_plan`, `build_hard_stratified_plan`):** Cycles deterministically across `(chart_type, compatible_question_type, difficulty, theme_id)` so no single template dominates.
2. **Unique Task IDs & `spec_hash` Tracking:** `generate_verified_dataset` tracks `seen_ids` and hashes full `ChartSpec` JSON (`spec_hash`); failed/ambiguous candidates retry with prime stride `slot.seed + attempt * 1000003` (`150` candidates dropped before accepting `312`).
3. **Uniqueness & Separation Margin Gates (`uniqueness.py`, `margin.py`):** Rejects ties on `argmax_argmin` / `rank_k` / `largest_change_between_periods`, enforces `>= 4.0 pp` slice separation (`pie_donut`), enforces `>= 0.04 * span` separation between compared values (`standard` / `hard` threshold bounds), and rejects points sitting on a reference threshold line.
4. **Anti-Leak Distractors (`anti_leak_v2`):** Grid-snaps MCQ distractors inside the visible plot scale and balances `comparison` boolean truth polarity (`50/50`) plus `trend_direction` options (`Peaks mid-series then declines`).

---

## 4. Real Examples Across Splits

- **Standard Baseline (`pp_013ed7d7` — `bar • value_lookup`):** Clean single-series `crop_yield_state` bar chart in `kg/ha`, easy difficulty, zero visual challenges; establishes perceptual baseline.
- **Hard Stacked Task (`pp_01486d4a` — `scatter • comparison`):** Combines `no_data_labels`, `legend_far_from_data`, and tight maxima (`Peak Shift = 145` vs `Weekday Avg = 135`) — both Flash-Lite models fail (`FAIL: False`) while probe Flash runs pass (`True`).
- **Hard Arithmetic + Trend (`pp_0138dd1d` — `line • ratio_or_percent_change`):** Stacks `no_data_labels`, `truncated_y_axis`, `low_res_or_jpeg_noise`, `dense_categories` (`2600 -> 2800 = +7.69%`), triggering `+12.0%` hallucinated misreads on both full Flash-Lite models.
