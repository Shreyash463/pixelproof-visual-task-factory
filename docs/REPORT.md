# PixelProof Technical Report (Innodata AI Hackathon — Track 2: Visual Task Factory)

> All counts, pass rates, pixel errors, and model scores in this report are read verbatim from [data/results/summary.json](file:///c:/Visual%20task%20Factory/data/results/summary.json), [docs/RESULTS.md](file:///c:/Visual%20task%20Factory/docs/RESULTS.md), and [docs/LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md).

---

## 1. Visual Capabilities & Application Domain

**Which visual capabilities matter most in real-world applications?**  
Enterprise **AI analyst copilots** and **automated operational reporting** routinely ingest charts embedded in slide decks, PDFs, and monitoring portals across finance, hospital bed management, energy dispatch, digital analytics, agriculture, retail fulfillment, and public-sector transit. In these workflows, a model must execute four coupled visual operations without external data tables:
1. **Color-to-Legend Binding:** Mapping a legend swatch to the correct series or slice even when colors are similar (`similar_colors`) or the legend is far from the plot (`legend_far_from_data`).
2. **Coordinate & Scale Grounding:** Interpolating bar heights, line markers, stacked segment heights, or pie slice angles relative to non-zero baselines (`truncated_y_axis`), two incompatible vertical axes (`dual_axis`), logarithmic ticks (`log_scale`), dense/rotated categories, or no printed value annotations (`no_data_labels`).
3. **Visual-Over-Text Arbitration:** Rejecting contradictory headlines or callouts (`misleading_title`) and reading the plotted geometry directly.
4. **Multi-Step Visual Arithmetic & Counting:** Summing, differencing, computing percent changes, finding `k`-th ranked series/categories (`rank_k`), and counting items strictly above a plotted threshold (`count_above_threshold` / `reference_line_threshold`).

**Why errors matter:** Unlike hallucinated prose, a misread chart yields an authoritative, specific number (for instance claiming a ward is below capacity when stacked occupancy exceeds threshold, or reporting `+12.0%` growth on a line chart whose actual plotted shift from `2600` to `2800` is `+7.69%`). Silent numeric mistakes corrupt budgets, dispatch plans, and compliance filings.

**Indian-context & domain realism:** All 10 chart themes use domain-realistic axes, units, and categories (e.g., INR Crore regional revenue across `Mumbai Metro`, `Bengaluru`, `Delhi NCR`; ward bed occupancy; state crop yield in `kg/ha`; monsoon rainfall across coastal/interior cities; neutral metro transit corridors `Line 1`..`Line 12`).

---

## 2. Automated Pipeline: Synthetic Images, Questions, and Provable Answers

Every task originates deterministically from `ChartSpec` (`pixelproof/models.py`):
1. **Spec Synthesis (`pixelproof/generator/specs.py`):** Stratified generators balance all 6 chart types (`bar`, `grouped_bar`, `stacked_bar`, `line`, `pie_donut`, `scatter`), 11 question types (`QuestionType`), 3 difficulty tiers, and 13 visual challenges (`263 / 312 = 84.3%` with `≥ 1` challenge across the v2.0.0 corpus).
2. **Deterministic Rendering (`pixelproof/generator/renderers/`):** Fixed-seed `matplotlib` (`Agg`, `1000x640`, palette-quantized PNG averaging `22.3 KB`) renders crisp axes and `#F4F6FA` plot interiors framed by `#1F2937` spines.
3. **Pure Spec-Derived Answers & Unambiguous Phrasing (`pixelproof/questions/`):** `compute_answer(spec, question_type)` computes the exact `reference_answer`, statistical `tolerance`, step-by-step `rationale`, and multiple-choice options (`choices`) directly from `ChartSpec`. In v2.0.0 (`templates.py`), multi-series `rank_k` and `scatter` templates were tightened to always specify the target series and entity type unambiguously (`"In the {series_name} series, which {entity} has the {ordinal}-highest value?"`).

---

## 3. Standard vs. Hard Split Architecture (`v2.0.0`)

To separate basic chart comprehension from brittle multi-challenge visual grounding, PixelProof partitions `312` verified tasks into two deterministic splits:
- **`standard` split (`216` tasks, seed `20260401`):** Balanced baseline coverage across `easy` (`37`), `medium` (`81`), and `hard` (`98`) complexity levels, retaining original `task_id`s for longitudinal comparability.
- **`hard` split (`96` tasks, seed `20269001`):** Every hard task enforces **stacked challenges** (`≥ 2` concurrent visual challenges, always including `no_data_labels`), `10–13` categories or `3–5` series, multi-step reasoning or `misleading_title`, tighter adjacent answer gaps (`≥ 0.04 * span`), and `anti_leak_v2=True` question generation.

---

## 4. Independent Answer Validation & Color-Name Guard

Reference answers are never validated by any LLM. Every task must pass **five independent deterministic gates** (`1,560 / 1,560` checks = `100.00%` pass rate across all `312` tasks):

1. **`render_fidelity` (`100.00%`, `312/312` pixel-verified):** `pixelproof/validation/render_fidelity.py` re-reads the plotted values directly from the image pixels with a non-ML checker: Pillow/NumPy locates the `#1F2937` plot spine box from RGB pixels, segments bars, line markers, pie wedges, and scatter markers by nearest palette color, and recovers raw data values from geometry. Across all `312` tasks: **mean pixel error `0.339%`**, **max `1.467%`** (strictly below the `1.500%` acceptance limit).
2. **`answer_recomputed` (`100.00%`):** Runs `compute_answer()` on the *pixel-recovered* values rather than the generator's `ChartSpec` and confirms agreement within tolerance.
3. **`differential_check` (`100.00%`):** A separate solver implementation (`pixelproof/validation/differential.py`) recomputes answers from raw values via independent logic and confirms identity.
4. **`uniqueness_and_margin` (`100.00%`):** Verifies zero ties on argmax/argmin/rank_k and enforces visual separation gaps above tolerance (including `≥ 4%` slice gap on `pie_donut` and `≥ 3.5%` threshold clearance on `count_above_threshold`).
5. **`name_color_consistency` (`100.00%`):** Added in v2.0.0 (`pixelproof/validation/name_color.py`) to forbid color tokens (`yellow`, `blue`, `purple`, `red`, `green`, `orange`, etc.) in category or series names so labels can never contradict plotted swatch colors. All `18` legacy `metro_ridership` tasks that originally used color-corridor labels were regenerated using neutral names (`Line 1`..`Line 12`, `Rapid Loop`) preserving task seeds/`task_id`s, with prior predictions marked `stale` and excluded from active scoring.

---

## 5. Text-Only Leakage Audit & Remediation (`anti_leak_v2`)

Every single task (`312 / 312 = 100%`) underwent text-only Gemini control evaluation (seeing *only* question text and choices, never pixels):
- **Overall Text-Only Control (`312/312`):** `19.87%` accuracy (95% Wilson CI `[15.82%, 24.65%]`) vs `11.22%` random-guessing baseline (`standard`: `19.91%`, `43/216` solved without image; `hard`: `19.79%`, `19/96` solved without image).
- **Root-Cause Audit ([docs/LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md)):** Analysis of baseline `gemini-3.5-flash-lite` text-only hits (`46/216` prior to migration) traced leakage to: `comparison` boolean polarity imbalance (`true` favored ~64% vs `false`), narrow/implausible MC numeric distractors (`A–D` out of chart range), and `trend_direction` phrasing skew.
- **Fixes Applied (`anti_leak_v2=True`):** Newly generated `hard` tasks and Live Lab generations enforce 50/50 boolean target balancing, grid-snapped plausible MC distractors bounded inside the visible scale, and 4 balanced `trend_direction` options (`"Peaks mid-series then declines"`). Existing standard tasks are retained untouched and excluded from the headline **Image-Required Core** (`250 / 312` tasks: `173` standard + `77` hard).

---

## 6. Multi-Model Evaluation, Disagreements & Statistically Honest Penalties

### Model Comparison (Headline: Image-Required Core Accuracy)

| Model | Role & Status | Coverage | Image-Required Core (95% CI) | All Tasks (95% CI) | Standard Core | Hard Core | Avg Latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-3.1-flash-lite` | `primary_full` (`complete`) | **312/312** | **76.40%** `[70.8%, 81.2%]` (`191/250`) | `78.21%` `[73.3%, 82.4%]` | **85.5%** (`148/173`) | **55.8%** (`43/77`) | `8,033 ms` |
| `gemini-3.5-flash-lite` | `standard_split_v1` (`partial`) | 151/312 | **88.80%** `[82.1%, 93.2%]` (`111/125`) | `89.40%` `[83.5%, 93.4%]` | `88.8%` (`111/125`) | — | `11,637 ms` |
| `gemini-4-hydrogen` | `comparison_flash` (`partial`) | 12/108 | **100.00%** `[67.6%, 100.0%]` (`8/8`) | `100.00%` (`12/12`) | `100.0%` (`4/4`) | `100.0%` (`4/4`) | `30,405 ms` |
| `gemini-3.6-flash` | `comparison_flash` (`partial`) | 8/108 | **100.00%** `[56.5%, 100.0%]` (`5/5`) | `100.00%` (`8/8`) | `100.0%` (`1/1`) | `100.0%` (`4/4`) | `53,508 ms` |
| `gemini-3.5-flash` | `comparison_flash` (`partial`) | 5/108 | **100.00%** `[51.0%, 100.0%]` (`4/4`) | `100.00%` (`5/5`) | `100.0%` (`1/1`) | `100.0%` (`3/3`) | `53,422 ms` |

### Key Empirical Findings (`gemini-3.1-flash-lite`, `312/312`)

1. **Severe Standard-to-Hard Degradation (`-29.7pp`):** While `gemini-3.1-flash-lite` reaches `85.5%` on the standard image-required core (`100.00%` on `easy`, `85.19%` on `medium`), accuracy plunges to **`55.8%`** (`43/77`) on the hard split (`71.13%` across all `hard`-complexity tasks).
2. **Chart-Type & Reasoning Weaknesses:** Strongest on `bar` (`86.44%`), `argmax_argmin` (`100.00%`), `trend_direction` (`95.45%`), and `comparison` (`94.55%`), while breaking sharply on **`scatter`** (`66.67%`, `[52.5%, 78.3%]`), **`rank_k`** (`48.15%`, `13/27`), **`count_above_threshold`** (`56.67%`, `17/30`), and **`sum_or_total`** (`60.98%`, `25/41`). Zero JSON parse failures across all `312` tasks prove errors stem from visual/arithmetic misreading rather than output formatting.
3. **Statistically Significant Challenge Penalties (Newcombe-Wilson 95% Diff CI):**
   - `no_data_labels` (`with n=138` vs `without n=174`): **`+22.0 pp` penalty** (`65.9%` vs `87.9%`, 95% CI `[+12.7, +31.2]pp`, **significant**).
   - `misleading_title` (`n=96` vs `216`): **`+16.7 pp` penalty** (`66.7%` vs `83.3%`, 95% CI `[+6.4, +27.5]pp`, **significant**).
   - `reference_line_threshold` (`n=61` vs `251`): **`+11.6 pp` penalty** (`68.8%` vs `80.5%`, 95% CI `[+0.1, +24.8]pp`, **significant**).
   - `dual_axis` (`n=12`, CI `[-22.5, +13.4]pp`) and `log_scale` (`n=15`, CI `[-23.4, +7.7]pp`) show wide CIs crossing `0` and are explicitly labeled **`not significant`** rather than over-interpreted.
4. **Top Recurring Failure Modes & Cross-Model Disagreements:** Top five combinations all pair arithmetic/counting with `no_data_labels`: `sum_or_total + no_data_labels` (`10` errors), `difference + no_data_labels` (`8`), `count_above_threshold + no_data_labels` (`7`), `rank_k + no_data_labels` (`7`), and `comparison + no_data_labels` (`4`). On `16` tasks evaluated by multiple models, stronger Flash models resolved subtle pixel geometry where `gemini-3.1-flash-lite` failed (e.g., `pp_01486d4a` hard scatter peak comparison, `pp_0138dd1d` hard line `+7.69%` change where `3.1-flash-lite` answered `12.0`, `pp_01390412` pie share `"C"` vs `"A"`).

---

## 7. Honest Limitations & Future Work

- **Free-Tier Quota Caps:** While `gemini-3.1-flash-lite` finished `312/312` image tasks and filled text-only control gaps to `312/312`, free-tier daily quota capped `gemini-3.5-flash-lite` (`151` non-stale standard tasks), `gemini-4-hydrogen` (`12`), `gemini-3.6-flash` (`8`), and `gemini-3.5-flash` (`5`). Smaller subsets retain wide Wilson CIs and are transparently labeled `partial`.
- **Synthetic Styling Scope:** Matplotlib `Agg` plots test foundational quantitative perception cleanly, though real financial PDFs also introduce merged tables, multi-chart layouts, and rotated watermarks—natural targets for PixelProof v3.
