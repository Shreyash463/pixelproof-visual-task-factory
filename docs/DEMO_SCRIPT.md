# PixelProof 2-Minute Demo Script (`https://drive.google.com/file/d/1bsJkubywVqyeiMoMfp5mRB_XnV1PXkZ2/view?usp=sharing`)

> Live Web App under test: https://pixelproof-visual-task-factory.onrender.com (local mirror: `http://127.0.0.1:8000`)

- **0:00 – 0:15 | Hook & Live Stats (`#top` Hero):**
  Open the PixelProof app (`https://pixelproof-visual-task-factory.onrender.com`). Read the headline *"We write the questions AI can’t cheat on"*, point out the live verified counts (`312` verified tasks: `216` standard + `96` hard; `1,560` non-ML checks passed; **`2` Models Compared** + `3` muted probe runs), and explain why silent chart misreads break analyst copilots.
- **0:15 – 0:40 | Five-Gate Pipeline & Verification Proof (`#pipeline` -> `#explorer`):**
  Click through Pipeline tabs `1..5` (`Spec -> Render -> Question -> Verify -> Evaluate`), showing how a single deterministic `ChartSpec` produces both the PNG pixels and provable answer. Scroll to `#explorer`, click **Hard (`96`)**, open a task modal, highlight `px err < 1.5%`, all **five** passing verification badges (including `name_color_ok`), and `"How the reference is defined"` for trend/correlation tasks.
- **0:40 – 1:10 | Live Lab Verification & Real Gemini Query (`#lab`):**
  Select a chart type (e.g., `stacked_bar` or `scatter`) and click **Generate & Verify** (`POST /api/generate`), wait ~1s as the skeleton resolves into a unique freshly verified chart, then click **Ask Gemini live** (`POST /api/evaluate-one`). Show the live elapsed-seconds timer and the explicit **"Answered by: <model>"** verdict card alongside the remaining daily quota (`<= 20`).
- **1:10 – 1:40 | The Hard-Split Collapse & Paired Comparison (`#results`):**
  Scroll to the Evaluation & Validation Dashboard. Point out the muted **Probe runs** strip (`n/a (n = 12/8/5)`), the **Paired Comparison** (`gemini-3.1-flash-lite` `76.4%` vs `gemini-3.5-flash-lite` `74.8%` on identical `250` Image-Required Core tasks, `Δ = +1.60pp`, McNemar *p* = `0.57`), and toggle **Standard (`216`) -> Hard (`96`)** to show both full models collapsing by ~29–30pp (`85.5% -> 55.8%` and `83.8% -> 54.5%`) while single `Standard` challenges alone rarely break significance.
- **1:40 – 2:00 | Failure Gallery, Honest Limitations & Close (`#results` -> `#dataset`):**
  Click **"Show more"** inside a grouped Failure Gallery card showing full MCQ option text (`D (87)` vs `A (62)`) and chain-of-thought reasoning (`pp_0139e390` — answer-before-reason prompt limitation), note free-tier probe limits and synthetic-to-real scope, and close at the downloadable `.zip` bundle (`#dataset`).
