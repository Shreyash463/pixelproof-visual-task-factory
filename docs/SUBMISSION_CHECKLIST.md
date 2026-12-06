# PixelProof Hackathon Submission Checklist

Confirm every deliverable below before submitting on Hack2Skill (Innodata AI Hackathon 2026 — Track 2):

- [ ] **GitHub Repository URL:** Public repo (`https://github.com/Shreyash463/pixelproof-visual-task-factory`) with passing CI badge and `v2.0.0` GitHub Release
- [ ] **Live Web Application URL:** Render URL (`PASTE_LIVE_URL_HERE`) responds `200 OK` on `/api/health` (`312` tasks) and loads all sections cleanly
- [ ] **2-Minute Demo Video URL:** Uploaded unlisted/public video (`PASTE_VIDEO_URL_HERE`) patched via `python scripts/set_urls.py <live-url> <video-url>`
- [ ] **Dataset Bundle (.zip):** Verified `tasks.jsonl`, 312 chart PNGs, `validation_report.json`, and `summary.json` attached to GitHub Release `v2.0.0` and downloadable via `/api/dataset/download`
- [ ] **Technical Report (`docs/REPORT.md`):** Answers all Track 2 brief questions with exact unconfounded statistics and honest limitations
- [ ] **Results & Leakage Reports (`docs/RESULTS.md`, `docs/LEAKAGE_ANALYSIS.md`):** Generated directly from `data/results/summary.json` with zero synthetic metrics
- [ ] **Submission Form Text (`SUBMISSION.md`):** One-line pitch, 150-word abstract, 400-word detailed description, and final URLs filled in cleanly
