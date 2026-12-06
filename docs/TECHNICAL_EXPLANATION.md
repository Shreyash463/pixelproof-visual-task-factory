# PixelProof Technical Explanation (Architecture, Design Decisions & Limits)

> **Team:** Clash Of Codes (Leader: Shreyash Dixit) — Innodata AI Hackathon 2026, Track 2: Visual Task Factory.

---

## 1. Design Decisions & Core Philosophy

1. **Single Deterministic `ChartSpec` as Source of Truth (`pixelproof/models.py`):**
   Every chart image (`1000x640` PNG), question string, MCQ choice set, tolerance, rationale, and reference answer is derived deterministically from a validated Pydantic v2 `ChartSpec` (`seed`, `spec_hash`). Keeping specification and rendering unified eliminates human annotation noise and makes any regenerated corpus byte-reproducible (`docker-repro` CI asserts `diff -u` parity across 312 `spec_hash`es).
2. **Non-ML Pixel Checker Instead of VLM Judges (`pixelproof/validation/render_fidelity.py`):**
   Evaluating vision models with another vision model introduces circularity. Instead, PixelProof uses Pillow + NumPy to detect the `#1F2937` plot spine box, segment bars, stacked segments, pie wedges, line markers, and scatter points strictly from RGB pixels, then recomputes the answer (`answer_recomputed`) directly from the *pixel-recovered* values rather than trusting the input spec.
3. **Standard vs. Hard Split Architecture (`pixelproof/constants.py`):**
   To isolate multi-challenge visual failure without breaking longitudinal baselines, `standard` (`216` tasks, seed `20260401`) preserves single- and mild-challenge baselines while `hard` (`96` tasks, seed `20269001`) stacks `>= 2` concurrent challenges, always removes data labels (`no_data_labels`), increases cardinality (`10–13` categories or `3–5` series), tightens separation margins (`>= 0.04 * span`), and enforces `anti_leak_v2`.
4. **Honest Statistics & Prompt/Coverage Discipline (`pixelproof/evaluation/stats.py`):**
   - Full `312/312` text-only control strips out text-guessable items (`62/312`, `19.87%` vs `11.22%` chance) into a **`250`-task Image-Required Core** (`173` standard, `77` hard).
   - `MIN_TASKS_FOR_COMPARISON = 30` prevents misleading rankings from tiny probe sweeps (`< 30` tasks render muted as `n/a (n = X)`).
   - Challenge penalties (`with - without` Newcombe Method 10 95% CI) are computed strictly within split plus `(split, question_type)` stratified matching so hard-split stacked challenges are never confounded with single perturbations on the `All` view.

---

## 2. Core Assumptions

- **Chart Geometry Without Tick-Text OCR:** Pixel verification intentionally avoids OCR on rendered axis labels or legend strings, verifying coordinate-to-value fidelity (`<= 1.500%` of axis span) and enforcing legend/label disambiguation deterministically via `name_color_consistency` instead. Mutation testing (`swap_category_labels`) documents this exact scope boundary cleanly.
- **Tolerances Tied to Axis Geometry:** Pixel interpolation accuracy varies slightly by chart geometry (`~0.339%` mean error across 312 tasks; max `1.467%`), so numeric answers use conservative axis-calibrated tolerances (`max(tol, ...)`), verified by differential solver agreement (`1e-4` exact).

---

## 3. Reused Components & Open-Source Libraries

- **Backend / Synthesis / Verification:** Python 3.13, `pydantic>=2`, `matplotlib` (`Agg` headless rasterizer), `numpy`, `Pillow` (RGB pixel recovery & JPEG artifact simulation), `FastAPI` + `uvicorn`, `google-genai` (official Gemini SDK).
- **Frontend:** `React 18`, `TypeScript`, `Vite`, `Tailwind CSS`, `GSAP` + `Lenis` (scroll-driven architecture), `lucide-react`.
- **QA & Tooling:** `pytest` + `pytest-cov`, `ruff`, `ESLint`, `tsc`, `Vitest` + Testing Library, `Docker`, `GitHub Actions`, `edge-tts`, `Playwright`, `imageio-ffmpeg`, `python-pptx`, `PyMuPDF`.

---

## 4. Model Choices & Justification

- **Full-Coverage Compared Models (`312/312`, `MIN_TASKS_FOR_COMPARISON = 30`):**
  - `gemini-3.1-flash-lite`: Chosen as high-throughput vision-capable Flash-Lite model able to complete all 312 image + 312 text-only control calls under free-tier quotas (`76.40%` Image-Required Core, `8033 ms` avg latency).
  - `gemini-3.5-flash-lite`: Chosen as a newer same-tier sibling on identical `312/312` tasks (`74.80%` Core, `9917 ms` avg latency), enabling an exact 250-task paired Newcombe + McNemar test (`Δ = +1.60 pp`, *p* = `0.5716`).
- **Secondary Probe Runs (`< 30` tasks):**
  - `gemini-4-hydrogen` (`n = 12`), `gemini-3.6-flash` (`n = 8`), and `gemini-3.5-flash` (`n = 5`) were probed to inspect whether higher-tier models solve specific multi-step disagreements (`pp_01486d4a`, `pp_0138dd1d`), then explicitly isolated as unranked probes when free-tier daily caps stopped collection below 30 tasks.
- **Offline Mock Adapter (`MockAdapter`):** Used exclusively in CI (`backend-and-frontend` and `docker-repro`) and unit tests so repeatability requires zero API secrets.

---

## 5. Prompt Design & Answer-Before-Reason Limitation

- Evaluation requests structured JSON (`{"answer": <value_or_letter>, "brief_reason": "<short explanation>"}` at prompt version `v1.0`).
- **Observed Prompt Ordering Limitation:** Requesting `"answer"` *before* `"brief_reason"` causes autoregressive models to emit a fast intuitive guess before working out arithmetic inside `"brief_reason"` — directly observed in `pp_0139e390` (`gemini-3.5-flash-lite`), where the model self-corrected inside `brief_reason` after already writing an incorrect `"answer"`. To preserve exact comparability across all 312 evaluations, prompt `v1.0` was kept fixed and a clean parser (`extract_answer_and_reason`) strips any leaked JSON fragments for display. CoT-first (`brief_reason` before `answer`) is flagged as an immediate `v2` ablation.

---

## 6. Generation & Independent Verification Pipeline

1. **Stratified Plan (`specs.py`):** Balances `chart_type`, `question_type`, difficulty, challenges, and domain theme; retries with `seed + attempt * 1000003` (`attempt < 35`) whenever any gate fails (`462` attempted -> `312` accepted, `32.47%` drop rate).
2. **Five Deterministic Gates (`pipeline.py`):**
   - `render_fidelity` (`100.00%`, `0.339%` mean / `1.467%` max pixel error)
   - `answer_recomputed` (`100.00%`)
   - `differential_check` (`100.00%`)
   - `uniqueness_and_margin` (`100.00%`)
   - `name_color_consistency` (`100.00%`, forbids 22 color tokens in series/category labels)
3. **Hardening via Mutation Testing (`mutation.py`):** Initial mutation testing across `435` synthetic mutants (`90.57%`) uncovered a silent fallback inside `_recover_line_values` (`render_fidelity.py` line 250) where dropped non-overlapping line series or pie images swapped onto line specs could echo `ser.values` back cleanly. Adding axis-spine continuity checks (`left_cov >= 0.65`, `bot_cov >= 0.48`) and non-overlapping empty-series guards raised kill rate to **`91.26%` (`397/435`)** while keeping `pixelproof validate` at `100.00%` (`312/312`).

---

## 7. Honest Limits

1. Only two models crossed `MIN_TASKS_FOR_COMPARISON = 30`; probe Flash models (`n <= 12`) remain statistically unranked.
2. Hard-split collapses (`-29.7pp` and `-29.3pp`) are empirically established solely on `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite`.
3. `LOW_RES_OR_JPEG_NOISE` blurs thin RGB line segments enough to trigger the line fallback under extreme mutation (`pp_014bc658`).
4. **Synthetic-to-Real Gap:** Clean Matplotlib charts isolate core visual-quantitative perception cleanly but do not capture multi-table PDF layouts or hand annotations.
5. Free-tier API quotas limit large-scale sweeps and require a `LIVE_EVAL_DAILY_CAP = 20` guard in production.
