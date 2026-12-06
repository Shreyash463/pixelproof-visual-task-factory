# PixelProof Technical Report (Innodata AI Hackathon — Track 2: Visual Task Factory)

> All counts, pass rates, pixel errors, and model scores in this report are read verbatim from [data/results/summary.json](file:///c:/Visual%20task%20Factory/data/results/summary.json), [docs/RESULTS.md](file:///c:/Visual%20task%20Factory/docs/RESULTS.md), and [docs/LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md).

---

## 1. Visual Capabilities & Application Domain

**Which visual capabilities matter most in real-world applications?**  
Enterprise **AI analyst copilots** and **automated operational reporting** routinely ingest charts embedded slide decks slide-by-slide across finance, hospital bed management, energy dispatch, digital analytics, agriculture, retail fulfillment, and public-sector transit. In these workflows, a model must execute four coupled visual operations without external data tables:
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

Every single task (`312 / 312 = 100%`) underwent text-only control evaluation (seeing *only* question text and choices, never pixels):
- **Overall Text-Only Control (`312/312`):** `19.87%` accuracy (95% Wilson CI `[15.82%, 24.65%]`) vs `11.22%` random-guessing baseline (`standard`: `19.91%`, `43/216` solved without image; `hard`: `19.79%`, `19/96` solved without image).
- **Root-Cause Audit ([docs/LEAKAGE_ANALYSIS.md](file:///c:/Visual%20task%20Factory/docs/LEAKAGE_ANALYSIS.md)):** Analysis of baseline `gemini-3.5-flash-lite` text-only hits (`46/216` prior to migration) traced leakage to: `comparison` boolean polarity imbalance (`true` favored ~64% vs `false`), narrow/implausible MC numeric distractors (`A–D` out of chart range), and `trend_direction` phrasing skew.
- **Fixes Applied (`anti_leak_v2=True`):** Newly generated `hard` tasks and Live Lab generations enforce 50/50 boolean target balancing, grid-snapped plausible MC distractors bounded inside the visible scale, and 4 balanced `trend_direction` options (`"Peaks mid-series then declines"`). Existing standard tasks are retained untouched and excluded from the headline **Image-Required Core** (`250 / 312` tasks: `173` standard + `77` hard).

---

## 6. Model Comparison, Paired Statistics & Honest Findings

### Compared Models (`n >= 30` threshold; Headline: Image-Required Core Accuracy)

| Model | Coverage | Image-Required Core (95% CI) | All Tasks (95% CI) | Standard Core | Hard Core | Avg Latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-3.1-flash-lite` | **312/312** | **76.40%** `[70.8%, 81.2%]` (`191/250`) | `78.21%` `[73.3%, 82.4%]` | **85.5%** (`148/173`) | **55.8%** (`43/77`) | `8,033 ms` |
| `gemini-3.5-flash-lite` | **312/312** | **74.80%** `[69.1%, 79.8%]` (`187/250`) | `75.64%` `[70.6%, 80.1%]` | **83.8%** (`145/173`) | **54.5%** (`42/77`) | `9,917 ms` |

**Probe Runs (`< 30` tasks — not statistically ranked):**  
`gemini-4-hydrogen` (`n = 12`, latency `30,405 ms`), `gemini-3.6-flash` (`n = 8`, `53,508 ms`), and `gemini-3.5-flash` (`n = 5`, `53,422 ms`) hit free-tier daily quota caps early and are shown as unranked probe runs (`n/a (n = X)`).

### Paired Comparison on Exact Same Tasks (Newcombe Method 10 + McNemar Exact)

Both `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite` evaluated all `312` tasks (`250` Image-Required Core tasks in common):
- **Headline Core (`n = 250`):** `76.40%` (`191/250`) vs `74.80%` (`187/250`) -> **Paired Δ = `+1.60 pp`** (95% Newcombe paired CI `[-2.58, +5.79] pp`, two-sided exact McNemar *p* = `0.5716`; both right = `175`, only `3.1` right = `16`, only `3.5` right = `12`, both wrong = `47`).
- **Standard Core (`n = 173`):** `+1.73 pp` (`[-2.80, +6.37] pp`, *p* = `0.6072`). **Hard Core (`n = 77`):** `+1.30 pp` (`[-7.69, +10.24] pp`, *p* = `1.0000`).
- **Interpretation:** On matched tasks, the two Flash-Lite models are statistically indistinguishable; neither solves multi-challenge chart reading reliably.

### Honest Findings: Hard-Split Collapse vs. Within-Split Single Challenges

1. **Severe Standard-to-Hard Collapse (Measured on Both Full Models):**  
   On the stacked `hard` split, `gemini-3.1-flash-lite` drops **`-29.7 pp`** (`85.5%` Standard Core -> `55.8%` Hard Core) and `gemini-3.5-flash-lite` drops **`-29.3 pp`** (`83.8%` -> `54.5%`). Hard-split measurements are strictly reported on these two `312/312` models.
2. **Why We Reject Confounded `All`-View Challenge Claims (`with - without`; negative = worse):**  
   Because every `hard`-split task activates `no_data_labels` and stacks `≥ 2` challenges, naive pooled deltas on the `All` view confound single challenges with the `hard` split itself. Evaluating challenges **strictly within the `standard` split (`n = 216`)**:
   - On **`gemini-3.1-flash-lite`**, **no single visual challenge reaches statistical significance** on its own (`reference_line_threshold`: `-9.9pp`, 95% CI `[-26.0, +1.7]`; `misleading_title`: `-7.2pp`, `[-23.3, +4.0]`; `no_data_labels`: `-7.0pp`, `[-21.8, +3.7]`).
   - On **`gemini-3.5-flash-lite`**, 12 of 13 single challenges are likewise `not significant`, with `reference_line_threshold` (`-16.9pp`, `[-33.5, -3.4]`) showing a marginal drop within Standard (while its `(split, question_type)` stratified matched effect across both splits is `-8.0pp`, CI `[-18.1, +2.2]`, `not significant`).
   - Across `(split, question_type)` matched strata on both models, **every single challenge's stratified 95% CI crosses zero** (`no_data_labels` `-8.3pp` `[-18.2, +1.6]` on `3.1-flash-lite` and `-5.8pp` `[-15.2, +3.7]` on `3.5-flash-lite`).
   - **Conclusion:** Individual visual perturbations rarely cause catastrophic failure alone; rather, **stacking multiple visual perturbations together with multi-step arithmetic (`sum_or_total`, `rank_k`, `count_above_threshold`) and tighter answer separation** triggers the ~29–30 pp collapse.
3. **Top Recurring Failure Modes & Chart Weaknesses:**  
   Across both compared models, weakest charts are **`scatter`** (`66.67%` on `3.1-flash-lite`, `60.42%` on `3.5-flash-lite`) and **`pie_donut`** (`71.74%` on `3.5-flash-lite`), and top combined failure buckets pair `no_data_labels` with `sum_or_total` (`20` errors), `count_above_threshold` (`16`), `difference` (`16`), `rank_k` (`13`), and `comparison` (`7`). On `24` documented disagreement cases (e.g., `pp_01486d4a` hard scatter, `pp_0138dd1d` hard line `+7.69%`), stronger probe Flash models occasionally succeeded where Flash-Lite failed, though sample sizes (`n <= 12`) forbid statistical ranking.

---

## 7. Honest Limitations & Future Work

1. **Answer-Before-Reasoning JSON Prompt Order:** The evaluation prompt (`v1.0`) requests `"answer"` before `"brief_reason"`. Inspecting raw responses confirms cases where a model outputs an initial guess in `"answer"` and then works out the right value inside `"brief_reason"` (e.g., `pp_0139e390`). This field order can understate raw reasoning capability and is retained here for consistency across runs while documented as a top candidate for CoT-first ablation in future versions.
2. **Unranked Secondary Probe Coverage (`< 30` Tasks):** Free-tier daily quotas stopped `gemini-4-hydrogen` (`n = 12`), `gemini-3.6-flash` (`n = 8`), and `gemini-3.5-flash` (`n = 5`) below `MIN_TASKS_FOR_COMPARISON = 30`. They are muted as probe runs (`n/a (n = X)`) and never statistically compared.
3. **Hard-Split Scope (`2` Full Models):** The `-29.7pp` (`85.5% -> 55.8%`) and `-29.3pp` (`83.8% -> 54.5%`) Standard-to-Hard collapses are measured strictly on `gemini-3.1-flash-lite` (`312/312`) and `gemini-3.5-flash-lite` (`312/312`).
4. **Synthetic-to-Real Gap:** Deterministic Matplotlib `Agg` plots capture foundational quantitative perception cleanly, though real enterprise PDFs also introduce merged tables, nested multi-panel dashboards, and stylized hand annotations.
5. **Free-Tier Operational & API Quota Limits:** Upstream daily and per-minute caps constrain large-scale sweeps; the hosted Live Lab enforces `LIVE_EVAL_DAILY_CAP = 20` per server instance to preserve interactive availability.

---

## 8. Project Links

- **GitHub Repository:** https://github.com/Shreyash463/pixelproof-visual-task-factory
- **Live Web App:** https://pixelproof-visual-task-factory.onrender.com
- **Demo Video:** https://drive.google.com/file/d/1bsJkubywVqyeiMoMfp5mRB_XnV1PXkZ2/view?usp=sharing

