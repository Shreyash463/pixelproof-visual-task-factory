# PixelProof Dataset Card (v2.0.0)

## Summary

- **Dataset Name:** PixelProof Visual Task Factory (`pixelproof-v2.0.0`)
- **Total Verified Tasks:** `312` (`tasks/tasks.jsonl` + `312` PNG images in `data/images/`)
  - `standard` split: `216` tasks (master seed `20260401`)
  - `hard` split: `96` tasks (master seed `20269001`, stacked challenges with `no_data_labels` and tight separation margins)
- **Image Resolution:** `1000 x 640` pixels, RGB/palette PNG (`22.3 KB` average, `6.79 MB` total)
- **Validation:** `100.00%` pass across all 5 deterministic gates (`1,560 / 1,560` checks)
- **Compared Models (`>= 30` tasks):** `gemini-3.1-flash-lite` (`312/312`), `gemini-3.5-flash-lite` (`312/312`)
- **Probe Runs (`< 30` tasks, unranked):** `gemini-4-hydrogen` (`12`), `gemini-3.6-flash` (`8`), `gemini-3.5-flash` (`5`)
- **License:** MIT ([LICENSE](file:///c:/Visual%20task%20Factory/LICENSE))

## Task Distribution

### By Split
| Split | Count | Construction Rules |
| --- | ---: | --- |
| `standard` | 216 | Balanced 6 chart types × 11 question types × 3 difficulty tiers |
| `hard` | 96 | Stacked challenges (`≥ 2`, always `no_data_labels`), `10–13` categories or `3–5` series, `0.04 * span` tighter adjacent gaps, `anti_leak_v2=True` |

### By Chart Type (6 types)
| Chart Type | Count |
| --- | ---: |
| `bar` | 59 |
| `grouped_bar` | 53 |
| `stacked_bar` | 46 |
| `line` | 60 |
| `pie_donut` | 46 |
| `scatter` | 48 |

### By Question Type (11 types)
| Question Type | Count |
| --- | ---: |
| `value_lookup` | 31 |
| `comparison` | 55 |
| `argmax_argmin` | 33 |
| `rank_k` | 27 |
| `difference` | 39 |
| `ratio_or_percent_change` | 16 |
| `sum_or_total` | 41 |
| `trend_direction` | 22 |
| `largest_change_between_periods` | 11 |
| `count_above_threshold` | 30 |
| `share_of_total` | 7 |

### By Difficulty Tier
| Difficulty | Count | Complexity Formula (`steps + len(challenges)`) |
| --- | ---: | --- |
| `easy` | 37 | `<= 2` |
| `medium` | 81 | `3..4` |
| `hard` | 194 | `>= 5` |

### Visual Challenges (263 / 312 tasks = 84.3% with ≥1 challenge)
`no_data_labels` (138), `misleading_title` (96), `legend_far_from_data` (64), `reference_line_threshold` (61), `similar_colors` (60), `gridline_clutter` (60), `low_res_or_jpeg_noise` (53), `dense_categories` (48), `rotated_labels` (48), `truncated_y_axis` (43), `overlapping_series` (31), `log_scale` (15), `dual_axis` (12).

## Schema (`tasks.jsonl`)

Each JSONL line conforms to `pixelproof.models.Task`:
- `task_id`, `split` (`"standard"` or `"hard"`), `seed`, `spec_hash`: unique deterministic identifiers
- `chart_type`, `question_type`, `answer_type`, `difficulty`, `visual_challenges`
- `question`, `choices` (A–D if multiple choice), `reference_answer`, `tolerance`, `rationale`, `alt_text`
- `spec`: complete `ChartSpec` (single source of truth; includes `anti_leak_v2` flag)
- `verification`: `VerificationRecord` containing `render_fidelity`, `answer_recomputed`, `differential_check`, `uniqueness_and_margin`, `name_color_consistency`, `text_only_control`, and `max_pixel_error_ratio`
