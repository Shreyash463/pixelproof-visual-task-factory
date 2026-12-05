# PixelProof 2-Minute Demo Script

- **0:00 – 0:20 | The 5-Step Pipeline (`#top` & `#pipeline`):**
  Open the PixelProof landing page (`http://127.0.0.1:8000`). Point to the hero metrics (`312` verified tasks: `216` standard + `96` hard, `1,560` checks passed, **`2` Models Compared** + `3` muted probe runs) and step smoothly through `#pipeline` (`Spec -> Render -> Question -> Verify -> Evaluate`). Explain how a single deterministic `ChartSpec` produces both the PNG image and provable answer without any LLM.
- **0:20 – 0:45 | Independent Verification Proof (`#explorer`):**
  Switch the Explorer split toggle to **Hard (`96`)** and click a task card. Show the measured pixel error (`< 1.5%` of span) computed by our non-ML pixel checker, all **five** passing verification badges (`render_fidelity`, `answer_recomputed`, `differential_check`, `uniqueness_margin`, `name_color_ok`), and the step-by-step rationale.
- **0:45 – 1:10 | Live Lab (`#lab`):**
  Pick a chart type and seed, click **Generate & Verify** (`POST /api/generate`), verify all 5 deterministic gates pass on the freshly synthesized chart, then click **Ask Gemini live** (`POST /api/evaluate-one`). Point to the live elapsed-seconds counter and the explicit model transparency label showing which exact model ID responded (or whether quota fallback switched models).
- **1:10 – 1:40 | The Hard-Split Collapse Insight (`#results`):**
  Scroll to the Evaluation & Validation Dashboard. Highlight **Paired Comparison** (`gemini-3.1-flash-lite` `76.4%` vs `gemini-3.5-flash-lite` `74.8%` across the identical `250` Image-Required Core tasks, `Δ = +1.60pp`, McNemar *p* = `0.57`) and flip **Standard (`216`) -> Hard (`96`)**: both full models collapse by ~29–30 percentage points (`85.5% -> 55.8%` and `83.8% -> 54.5%`). Point out that single challenges inside `Standard` mostly stay insignificant (`with - without`), proving stacked challenges + multi-step reasoning drive the breakdown.
- **1:40 – 2:00 | Grouped Failure Gallery & Honest Limitations (`#results` & `#dataset`):**
  Show how failures are grouped by task with full MCQ choice text (e.g., `D (87)` vs `A (62)`), point to the muted probe-run strip (`n < 30` free-tier Flash caps) and synthetic-vs-PDF limitations, and finish at the downloadable dataset bundle.
