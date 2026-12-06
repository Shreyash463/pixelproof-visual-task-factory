# PixelProof Tools, Models & AI Assistance Declaration

> **Team:** Clash Of Codes (Leader: Shreyash Dixit) — Innodata AI Hackathon 2026, Track 2: Visual Task Factory.

Per hackathon rules, every AI assistant, evaluated model, external service, and software dependency used in PixelProof is declared transparently below.

---

## 1. AI Coding Assistants & Ideation Tools Used

| Tool | Access Surface | Models / Capabilities Used | Specific Role in Project |
| --- | --- | --- | --- |
| **Google Antigravity** | Agentic Coding IDE | Models selected within the IDE workspace | Scaffolding & iterative engineering of Python backend (`pixelproof/`), React 18 frontend (`frontend/`), test suites (`tests/`, Vitest), mutation testing harness, browser UI/UX QA automation, Playwright demo recording, and Solution Deck packaging |
| **Claude** | `Claude.ai` web interface | Interactive frontier chat models on Claude.ai | Initial architecture planning, drafting Hackathon prompt checklists, and reviewing intermediate methodology & statistical summaries |

---

## 2. Evaluated Target Models (Gemini API via `google-genai`)

All evaluated model IDs recorded verbatim in `data/results/summary.json`:

| Model ID | Role | Corpus Coverage | Access Method |
| --- | --- | ---: | --- |
| `gemini-3.1-flash-lite` | Full compared model (`text_only` control + multimodal) | `312 / 312` | Gemini Developer API (free tier) |
| `gemini-3.5-flash-lite` | Full compared model (multimodal) | `312 / 312` | Gemini Developer API (free tier) |
| `gemini-4-hydrogen` | Secondary probe run (`< 30` threshold, unranked) | `12 / 312` | Gemini Developer API (free tier) |
| `gemini-3.6-flash` | Secondary probe run (`< 30` threshold, unranked) | `8 / 312` | Gemini Developer API (free tier) |
| `gemini-3.5-flash` | Secondary probe run (`< 30` threshold, unranked) | `5 / 312` | Gemini Developer API (free tier) |
| `MockAdapter` | Offline deterministic mock evaluator | CI / Docker (`12`-task repro) | Local deterministic code (`pixelproof/evaluation/adapters/mock.py`) |

> Note: Hosted Live Lab (`POST /api/evaluate-one`) queries Gemini live strictly when clicked by a user, capped at `LIVE_EVAL_DAILY_CAP = 20` requests per day.

---

## 3. Media, Narration & Automation Tooling

- **`edge-tts` (`en-IN-NeerjaNeural`):** Used solely to synthesize clear voice narration for `demo/pixelproof-demo.mp4` (`+8%` speech rate, normalized via `imageio-ffmpeg` to `-16 LUFS`).
- **`Playwright` (`Chromium` headless):** Used for automated UI QA sweeps (`127.0.0.1:8000` & live Render), recording the 1080p walkthrough video (`scripts/record_demo.py`), and capturing live screenshots for Slide 6 of `PixelProof_Solution_Deck.pdf`.
- **`imageio-ffmpeg`:** Bundled FFmpeg binary (`ffmpeg-win-x86_64`) for H.264/AAC encoding, LUFS loudness normalization, and 3-second QA frame extraction.
- **`python-pptx`, `pywin32` (Microsoft PowerPoint 16.0 COM), `PyMuPDF` (`fitz`):** Used to populate the organizer template (`Innodata _ IDEA SUBMISSION.pptx`) cleanly, export `docs/PixelProof_Solution_Deck.pdf`, and inspect all 11 rendered PDF slides visually.

---

## 4. Core Application Stack & Libraries

- **Python Backend & Pipeline:** `Python 3.13`, `FastAPI`, `uvicorn`, `Pydantic v2`, `matplotlib` (`Agg`), `numpy`, `Pillow`, `pytest`, `pytest-cov`, `ruff`.
- **Frontend:** `React 18`, `TypeScript`, `Vite`, `Tailwind CSS`, `GSAP`, `Lenis`, `lucide-react`, `ESLint`, `Vitest`, `@testing-library/react`.
- **Infrastructure & CI/CD:** `Docker` (`node:22-slim` + `python:3.13-slim`), `Docker Compose`, `Render` Blueprint (`render.yaml`), `GitHub Actions` (`ruff`, `pytest`, `MockAdapter` smoke check, frontend build, `docker-repro`), and `GitHub Releases` (`v2.0.0`).
