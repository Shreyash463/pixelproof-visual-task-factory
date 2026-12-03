# PixelProof 2-Minute Demo Script

- **0:00 – 0:20 | Hook & Problem (Hero + Why It Matters):**
  Show the PixelProof landing page (`http://127.0.0.1:8000`). Point to the headline *"We write the questions AI can't cheat on"*, the live counters (`216` verified tasks, `864` deterministic checks), and explain why silent chart misreads in financial, clinical, and energy reports break AI analyst copilots.
- **0:20 – 0:50 | The 5-Step Pipeline (`#pipeline`):**
  Scroll smoothly through the pinned 5-step pipeline (`Spec -> Render -> Question -> Verify -> Evaluate`). Highlight how a single `ChartSpec` generates both the PNG image and the provable reference answer, and how the zero-ML pixel reader re-extracts bar heights / markers / slice areas directly from the pixels without touching any LLM.
- **0:50 – 1:15 | Task Explorer & Verification Proof (`#explorer`):**
  Filter by `misleading_title` or `truncated_y_axis`. Open a task modal, show the measured pixel error (`< 1.5%` of span), all four green verification badges, the step-by-step rationale, and the stored model verdict.
- **1:15 – 1:40 | Live Lab (`#lab`):**
  Pick a chart type and seed, click **Generate & Verify** (`POST /api/generate`), watch the freshly rendered chart and live 4-gate verification pass, then click **Ask Gemini live** (`POST /api/evaluate-one`) to compare Gemini's live response against the provable ground truth.
- **1:40 – 2:00 | Results Dashboard & Close (`#results` & `#dataset`):**
  Show the Wilson 95% confidence intervals, the text-only control baseline vs chance, the visual challenge penalty chart, and real model failure cards. Finish at the Dataset Download bundle (`python -m pixelproof all`).
