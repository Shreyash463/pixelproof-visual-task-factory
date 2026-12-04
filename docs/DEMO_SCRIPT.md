# PixelProof 2-Minute Demo Script

- **0:00 – 0:20 | Hook & Problem (Hero + Why It Matters):**
  Show the PixelProof landing page (`http://127.0.0.1:8000`). Point to the headline *"We write the questions AI can’t cheat on"*, the live counters (`312` verified tasks: `216` standard + `96` hard; `1,560` deterministic checks; `5` evaluated models), and explain why silent chart misreads in financial, clinical, and energy reports break AI analyst copilots.
- **0:20 – 0:50 | The 5-Step Pipeline (`#pipeline`):**
  Scroll smoothly through the 5-step pipeline (`Spec -> Render -> Question -> Verify -> Evaluate`). Highlight how a single `ChartSpec` generates both the PNG image and the provable reference answer, and how the non-ML pixel checker re-reads plotted values directly from the PNG pixels without touching any LLM.
- **0:50 – 1:15 | Task Explorer & Verification Proof (`#explorer`):**
  Toggle **Standard** vs **Hard** splits and filter by `misleading_title` or `truncated_y_axis`. Open a task modal, show the measured pixel error (`< 1.5%` of span), all five green verification badges (including `name_color_consistency`), the step-by-step rationale, and the stored model verdicts.
- **1:15 – 1:40 | Live Lab (`#lab`):**
  Pick a chart type and seed, click **Generate & Verify** (`POST /api/generate`), watch the freshly rendered chart and live 5-gate verification pass, then click **Ask Gemini live** (`POST /api/evaluate-one`) to watch the running timer and compare Gemini's live response against the provable ground truth.
- **1:40 – 2:00 | Results Dashboard & Close (`#results` & `#dataset`):**
  Toggle All/Standard/Hard splits, highlight **Image-Required Core** as the headline accuracy alongside Wilson 95% confidence intervals, Newcombe-Wilson challenge penalty significance labels, **Where Models Disagree** comparisons, and the failure gallery. Finish at the Dataset Download bundle (`python -m pixelproof all`).
