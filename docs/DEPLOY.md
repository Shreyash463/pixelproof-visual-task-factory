# Deploying PixelProof on Render (Blueprint Guide)

PixelProof ships as a single Docker web service (`render.yaml` + multi-stage `Dockerfile`) serving both the FastAPI API and the built React frontend from `/`, bundling all **312 verified chart images** (`216` standard + `96` hard) and committed evaluation reports.

---

## Step-by-Step Render Deployment

1. Open the Render Dashboard ([dashboard.render.com](https://dashboard.render.com)) and click **New +** -> **Blueprint**.
2. Connect your GitHub account and select repository **`Shreyash463/pixelproof-visual-task-factory`** (branch `main`).
3. Render reads [`render.yaml`](file:///c:/Visual%20task%20Factory/render.yaml) automatically:
   - **Service:** `pixelproof-visual-task-factory` (`runtime: docker`, `plan: free`)
   - **Health Check:** `/api/health`
   - **Daily Quota Guard:** `LIVE_EVAL_DAILY_CAP=20`
4. Configure environment variables when prompted (`sync: false` fields):
   - **`GEMINI_API_KEY`**: Paste your Gemini API key cleanly. *(Optional — if omitted, the app still starts and serves all 312 verified tasks, statistics, and stored predictions, while `/api/evaluate-one` returns cached predictions or a friendly `503` message.)*
   - **`EVAL_MODELS`** *(optional)*: Comma-separated override (e.g., `gemini-3.1-flash-lite,gemini-3.5-flash-lite`). Leave blank to auto-discover.
   - **`ALLOWED_ORIGINS`**: Set to your deployed Render URL once assigned (e.g., `https://pixelproof-visual-task-factory.onrender.com`).
5. Click **Apply** / **Deploy** and wait for the Docker build (builds React with Node 22, installs Python deps, verifies 312 PNGs exist, binds `$PORT`).

> **Free-Tier Sleep Note:** Render's free web service spins down after 15 minutes of inactivity. The first request after sleep typically takes **30–60 seconds** to wake up; subsequent navigation and API calls respond normally.

---

## Post-Deploy Smoke-Test Checklist

1. **Health endpoint:** Open `<YOUR_RENDER_URL>/api/health` -> verify JSON `{"status": "ok", "dataset_loaded": 312, ...}`.
2. **Hero & Split Filters:** Open `<YOUR_RENDER_URL>/` -> verify **312 Verified Tasks** (`216 std + 96 hard`), **1,560 Checks Passed**, and **Models Compared** counter load with `0` browser console errors.
3. **Explorer & Modal:** Filter by **Hard**, click any task card, and verify the chart image and 5 verification badges load cleanly.
4. **Live Lab:** Click **Generate & Verify** (`POST /api/generate`), confirm the freshly synthesized chart + 5 green checks appear, then click **Ask Gemini live** (`POST /api/evaluate-one`) to confirm the exact responding model ID renders alongside the daily cap counter (`20`).
5. **Security Check:** Open DevTools Network tab -> verify zero `.env` or `GEMINI_API_KEY` values ever appear in client bundles or API responses.
