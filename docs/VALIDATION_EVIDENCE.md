# PixelProof Validation Evidence & Manual-Fix Log

> **Team:** Clash Of Codes (Leader: Shreyash Dixit) — Innodata AI Hackathon 2026, Track 2: Visual Task Factory.  
> All metrics below are taken directly from committed tool logs in `evidence/`, `data/exports/validation_report.json`, `data/results/summary.json`, and `evidence/mutation/mutation_report.json`.

---

## 1. Evidence Artifact Index

| Evidence File | Scope & Verified Summary |
| --- | --- |
| [evidence/pytest_cov.txt](../evidence/pytest_cov.txt) | `27 passed` (`tests/test_api.py`, `test_config_and_models.py`, `test_evaluation.py`, `test_generator_and_challenges.py`, `test_mutation.py`, `test_questions_and_answers.py`, `test_scripts.py`, `test_validation_pipeline.py`), **`91%` line coverage** (`3,940` statements) |
| [evidence/ruff.txt](../evidence/ruff.txt) | `ruff check pixelproof tests scripts` — `All checks passed!` |
| [evidence/frontend_checks.txt](../evidence/frontend_checks.txt) | `eslint`, `tsc --noEmit`, `vitest run` (`8 passed`), and `vite build` clean |
| [evidence/validate_output.txt](../evidence/validate_output.txt) | `python -m pixelproof validate` — `Validated 312 tasks: render_fidelity=100.00%, mean_px_err=0.339%` |
| [evidence/validation_report.json](../evidence/validation_report.json) | Machine-readable per-check & per-chart-type breakdown across `462` attempted / `312` accepted tasks |
| [evidence/mutation/mutation_report.json](../evidence/mutation/mutation_report.json) | Deterministic mutation summary (`435` mutants, `397` killed = **`91.26%`**, `38` survived) |
| [evidence/mutation/mutants.jsonl](../evidence/mutation/mutants.jsonl) | Per-mutant outcomes (`render_fidelity`, `answer_recomputed`, `differential_check`, `uniqueness_and_margin`, `name_color_consistency`) |
| `evidence/mutation/examples/` | 6 before/after PNG image pairs visually documenting broken renders vs. originals |
| [evidence/model_summaries.json](../evidence/model_summaries.json) | Clean extract of compared models (`>= 30`), probe runs (`< 30`), and text-only control |
| [evidence/failure_cases_12.md](../evidence/failure_cases_12.md) | 12 curated real model failure cases ([JSON](../evidence/failure_cases_12.json)) with question, reference, and per-model answers |
| [evidence/ci_runs.md](../evidence/ci_runs.md) | GitHub Actions CI run links and pass history |

---

## 2. Five Independent Verification Gates (`312` Tasks, `1,560 / 1,560` Checks)

| Check | Pass Rate | Verified Count | Key Metric / Threshold |
| --- | ---: | ---: | --- |
| `render_fidelity` | **100.00%** | `312 / 312` | Non-ML pixel recovery mean error **`0.339%`**, max **`1.467%`** (limit `1.500%`) |
| `answer_recomputed` | **100.00%** | `312 / 312` | Answer recomputed strictly from recovered PNG pixel values |
| `differential_check` | **100.00%** | `312 / 312` | Independent solver parity check (`1e-4` numeric tolerance) |
| `uniqueness_and_margin` | **100.00%** | `312 / 312` | Zero ties; `>= 4.0pp` pie gap; `>= 0.04 * span` value separation |
| `name_color_consistency` | **100.00%** | `312 / 312` | Zero color tokens in category/series names across all specs |

- **Corpus Acceptance Efficiency:** `462` candidate charts synthesized -> `150` rejected (`32.47%` drop rate) -> **`312` accepted** (`216` standard + `96` hard).
- **Text-Only Control Baseline (`312 / 312` on `gemini-3.1-flash-lite`):** `19.87%` overall (`[15.82%, 24.65%]` vs `11.22%` chance), isolating **`250 / 312` Image-Required Core** tasks (`173` standard + `77` hard).

---

## 3. Mutation Testing Summary ([docs/MUTATION_TESTING.md](MUTATION_TESTING.md))

- **Evaluated Corpus:** `435` deterministic mutants (`seed=20261206`) across `15` image/spec and answer mutation operators.
- **Overall Kill Rate:** **`91.26%`** (`397 / 435` killed; `100.0%` on all `148` answer mutants, `100.0%` on `change_pie_share`, `rotate_categories`, `swap_task_image`, and `inject_color_name_conflict`).
- **Verifier Hardening Result:** Initial mutation run (`90.57%`) revealed missing-series fallback holes in `_recover_line_values` and missing spine-continuity validation in `_detect_plot_box`; patching both without breaking existing tasks kept `pixelproof validate` at **`100.00%` (`0.339%`)** and raised kill rate to **`91.26%`**. All `38` remaining survivors (`34` tick-label swaps outside OCR scope, `1` `OVERLAPPING_SERIES` occlusion exemption, `3` `LOW_RES_OR_JPEG_NOISE` line blurs) are analyzed in [MUTATION_TESTING.md](MUTATION_TESTING.md).

---

## 4. Paired Model Comparison (`MIN_TASKS_FOR_COMPARISON = 30`)

- **`gemini-3.1-flash-lite` (`312/312`):** **`76.40%`** Image-Required Core (`191/250`, 95% CI `[70.76%, 81.24%]`), `78.21%` All Tasks; **`85.55%`** Standard Core (`148/173`) -> **`55.84%`** Hard Core (`43/77`).
- **`gemini-3.5-flash-lite` (`312/312`):** **`74.80%`** Image-Required Core (`187/250`, 95% CI `[69.07%, 79.78%]`), `75.64%` All Tasks; **`83.82%`** Standard Core (`145/173`) -> **`54.55%`** Hard Core (`42/77`).
- **Paired Difference (`250` shared core tasks):** **`+1.60 pp`** (`95%` Newcombe paired CI `[-2.58, +5.79] pp`, two-sided exact McNemar *p* = `0.5716`; `175` both right, `16` only `3.1` right, `12` only `3.5` right, `47` both wrong).
- **Probe Runs (`< 30` tasks, muted / unranked):** `gemini-4-hydrogen` (`n = 12`), `gemini-3.6-flash` (`n = 8`), `gemini-3.5-flash` (`n = 5`).

---

## 5. Documented Manual Fixes (Derived Verbatim from `git log`)

Per judging guidelines favoring transparent engineering history over silent edits:

| Commit | Change Summary & Root Cause |
| --- | --- |
| `80a723c` | **CI Python Runtime Pin (`ci.yml`):** Initial CI run `47166575817` failed on Python 3.11 vs pinned `numpy==2.5.5`; updated CI runner to Python `3.13` (verified in run `47166743274`). |
| `bed3e02` | **Color-Name Disambiguation & Anti-Leak (`name_color_consistency`):** `metro_ridership` initially used color-corridor labels (`"Yellow Line"`, `"Blue Line"`), contradicting rendered swatch colors; added `name_color_consistency` (`pixelproof/validation/name_color.py`), regenerated those 18 tasks with neutral names (`Line 1`..`Line 12`, `Rapid Loop`) preserving seeds/`task_id`s, and marked affected prior predictions `stale`. Also added `96`-task `hard` split and `anti_leak_v2`. |
| `3445421` | **Corpus Expansion & Evaluation Results Recording:** Regenerated `312`-task corpus (`216` standard + `96` hard) and committed real multi-model JSONL outputs (`312/312` text-only + `gemini-3.1-flash-lite` + probe sweeps). |
| `c4a3902` / `71e4290` / `dd49aa0` | **Honest Small-Sample Gating & Paired Statistics:** Completed `312/312` on `gemini-3.5-flash-lite`; introduced `MIN_TASKS_FOR_COMPARISON = 30`, separated `< 30` probe runs (`n/a (n = X)`), removed pooled confounding claims on `All` challenge deltas in favor of within-split (`Standard` / `Hard`) and `(split, question_type)` stratified effects, and added paired McNemar/Newcombe stats. |
| `docker-repro` CI finding | **Legacy Standard vs. Current Hard `spec_hash` Transparency:** Inside Docker, regenerating from `master_seed=20260401` matches all `312` `task_id`s and all `96` `hard`-split `spec_hash`es (`pp_0138683e`..`pp_01667cf1`) byte-for-byte with committed `tasks.jsonl`, and consecutive container runs produce identical `312` `spec_hash`es. The `216` legacy `standard` tasks retain their original `v1` category-count `spec_hash`es in `tasks.jsonl` so historical 312-task Gemini evaluations were never invalidated. |
| `f67bdc8` | **Live Lab Stale-Image Fix & Reasoning Cleanup:** Fixed same-seed chart swaps in Live Lab (`/api/generate` hashing all params into `ep_<12hex>` + `?v=spec_hash` + `Cache-Control: no-store` on ephemeral images) and added `extract_answer_and_reason` to clean raw JSON blobs such as `pp_0139e390`. |
| `8ae691e` | **Frontend Responsive & Accessibility Fixes:** Added `<TruncatedReason>` `Show more` / `Show less`, `AbortController` out-of-order guard in `LiveLab`, aligned modals (`lg:items-start`), and fixed `390px` `Compared Models` badge wrapping (`min-w-[760px]` + `whitespace-nowrap`). |
| Current Pass | **Verifier Hardening via Mutation Testing:** Fixed `_detect_plot_box` spine-continuity and `_recover_line_values` empty-series guards (`render_fidelity.py`), eliminating silent fallback survivors while holding `312/312` validation at `100.00%` (`mean_px_err = 0.339%`). |
