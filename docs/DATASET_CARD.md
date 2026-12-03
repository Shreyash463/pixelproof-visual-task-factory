# PixelProof Dataset Card (v1.0.0)

## Summary

- **Dataset Name:** PixelProof Visual Task Factory (`pixelproof-v1.0.0`)
- **Total Verified Tasks:** 216 (`tasks/tasks.jsonl` + 216 PNG images in `data/images/`)
- **Image Resolution:** `1000 x 640` pixels, RGB/palette PNG (`20.7 KB` average, `4.37 MB` total)
- **Deterministic Master Seed:** `20260401`
- **License:** MIT

## Task Distribution

### By Chart Type (6 types)
| Chart Type | Count |
| --- | ---: |
| `bar` | 43 |
| `grouped_bar` | 37 |
| `stacked_bar` | 30 |
| `line` | 44 |
| `pie_donut` | 30 |
| `scatter` | 32 |

### By Question Type (11 types)
| Question Type | Count |
| --- | ---: |
| `value_lookup` | 31 |
| `comparison` | 32 |
| `argmax_argmin` | 33 |
| `rank_k` | 18 |
| `difference` | 23 |
| `ratio_or_percent_change` | 11 |
| `sum_or_total` | 23 |
| `trend_direction` | 15 |
| `largest_change_between_periods` | 7 |
| `count_above_threshold` | 17 |
| `share_of_total` | 6 |

### By Difficulty Tier
| Difficulty | Count | Complexity Formula (`steps + len(challenges)`) |
| --- | ---: | --- |
| `easy` | 37 | `<= 2` |
| `medium` | 81 | `3..4` |
| `hard` | 98 | `>= 5` |

### Visual Challenges (167 / 216 tasks = 77.3% with ≥1 challenge)
`no_data_labels` (41), `misleading_title` (37), `reference_line_threshold` (36), `legend_far_from_data` (33), `similar_colors` (32), `gridline_clutter` (30), `dense_categories` (29), `low_res_or_jpeg_noise` (29), `rotated_labels` (23), `truncated_y_axis` (21), `overlapping_series` (19), `log_scale` (8), `dual_axis` (6).

## Schema (`tasks.jsonl`)

Each JSONL line conforms to `pixelproof.models.Task`:
- `task_id`, `seed`, `spec_hash`: unique deterministic identifiers
- `chart_type`, `question_type`, `answer_type`, `difficulty`, `visual_challenges`
- `question`, `choices` (A–D if multiple choice), `reference_answer`, `tolerance`, `rationale`, `alt_text`
- `spec`: complete `ChartSpec` (single source of truth)
- `verification`: `VerificationRecord` containing `render_fidelity`, `answer_recomputed`, `differential_check`, `uniqueness_and_margin`, `text_only_control`, and `max_pixel_error_ratio`
