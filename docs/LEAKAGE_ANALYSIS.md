# Text-Only Leakage Analysis

> Based on the real `text_only` control run of `gemini-3.5-flash-lite` across all `216` standard-split tasks (`46 / 216` solved without the chart image = `21.30%`, 95% Wilson CI `[16.36%, 27.23%]`, vs expected random-chance baseline `11.00%`).

## 1. Summary of Tasks Solved Without the Image

Out of `216` standard tasks, **`46` tasks** were answered correctly without seeing the chart image, leaving **`170` tasks** in the **image-required core**.

### Breakdown by `(question_type, answer_type)`

| Question Type | Answer Type | Text-Only Solved | Why It Leaked / Chance Rate |
| --- | --- | ---: | --- |
| `comparison` | `categorical` | 7 | Binary 50% random choice between the two named categories (`pp_0137f4a0`, `pp_013f15b5`, `pp_01421b0c`, `pp_014a7177`, `pp_014b87de`, `pp_014c2289`, `pp_014fe17a`) |
| `trend_direction` | `multiple_choice` | 7 | Option D (`"Flat / unchanged"` / `"All points identical"`) was an unused distractor, raising effective chance from 25% to ~33%, and `scatter` trend tasks skewed toward positive slope (`pp_015a3817`, `pp_013e5c1b`, `pp_014239fb`, `pp_0143eb0d`, `pp_0166c92f`, `pp_014e8d35`, `pp_014fc28b`) |
| `difference` | `multiple_choice` | 5 | Distractors included `va + vb` (wrong operation, much larger magnitude) or un-snapped decimal values (`diff * 0.65`) that stood out from grid-aligned integers (`pp_013b18e6`, `pp_013c6d2b`, `pp_013d8392`, `pp_01551c40`, `pp_0146d175`) |
| `argmax_argmin` | `categorical` | 5 | World-knowledge priors on domain names (e.g., `Desktop`, `Jan`, `Neurology`, `2024 Season`) (`pp_013778e4`, `pp_0141fc1d`, `pp_0184185f`, `pp_014e4f57`, `pp_014f08f1`) |
| `comparison` | `boolean` | 4 | Binary 50% true/false guessing, plus slight polarity imbalance (`pp_013adb08`, `pp_013c2f4d`, `pp_0144c396`, `pp_014998ee`) |
| `rank_k` | `categorical` | 4 | Domain-prior guessing on state/channel names (`pp_01373b06`, `pp_0138516d`, `pp_013cab09`, `pp_014f27e0`) |
| `argmax_argmin` | `multiple_choice` | 3 | 25% MC chance (`pp_01433173`, `pp_0144a4a7`, `pp_016bbd76`) |
| `sum_or_total` | `multiple_choice` | 2 | 25% MC chance / scale mismatch in distractors (`pp_013967d4`, `pp_014258ea`) |
| `count_above_threshold` | `multiple_choice` | 2 | 25% MC chance (`pp_013a027f`, `pp_014dfb2b`) |
| `largest_change_between_periods` | `multiple_choice` | 2 | 25% MC chance (`pp_013a5f4c`, `pp_013d64a3`) |
| `value_lookup` | `multiple_choice` | 2 | 25% MC chance (`pp_013de05f`, `pp_014d4191`) |
| `rank_k` | `multiple_choice` | 2 | 25% MC chance (`pp_014a14aa`, `pp_01505d36`) |
| `ratio_or_percent_change` | `multiple_choice` | 1 | 25% MC chance (`pp_0138138f`) |

## 2. Template & Generator Fixes Applied

For all newly generated tasks (`hard` split and future generations):
1. **Strict 50/50 Boolean Polarity Balancing:** `comparison` boolean questions alternate target polarity deterministically per chart type (`seed` parity) so `True` and `False` are balanced 50/50 rather than biased by category order.
2. **Grid-Aligned, Scale-Matched Multiple-Choice Distractors:** `_build_numeric_choices` now generates distractors snapped to the same `minor_step` and formatting precision as the true value (no `va + vb` scale outliers or unaligned decimals like `diff * 0.65`).
3. **Balanced `trend_direction` Options:** Replaced never-used `"Flat / unchanged"` / `"All points identical"` options with four genuinely occurring chart patterns (`"Consistently increasing"`, `"Consistently decreasing"`, `"Peak mid-series then decline"`, `"Fluctuating / mixed"`), and generate all four patterns deterministically.
4. **Domain-Neutral Ranking & Lookup:** Preserved existing 216 standard tasks unchanged (with their text-only flags intact), while promoting **Image-Required Core Accuracy** as the headline dashboard metric.
