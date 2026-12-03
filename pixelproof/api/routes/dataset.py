"""Dataset zip archive download endpoint with size guard."""

from __future__ import annotations

import io
import zipfile

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from pixelproof.constants import MAX_DOWNLOAD_ZIP_BYTES

router = APIRouter(prefix="/api/dataset", tags=["dataset"])


@router.get("/download")
def download_dataset(request: Request) -> StreamingResponse:
    state = request.app.state.pp
    cfg = state.config

    if not cfg.tasks_jsonl_path.exists():
        raise HTTPException(status_code=404, detail="Dataset has not been generated yet.")

    # Pre-check raw size guard
    raw_total = cfg.tasks_jsonl_path.stat().st_size
    for t in state.tasks:
        img_p = cfg.images_dir / t.image_filename
        if img_p.is_file():
            raw_total += img_p.stat().st_size
    if raw_total > MAX_DOWNLOAD_ZIP_BYTES:
        raise HTTPException(status_code=413, detail="Dataset archive exceeds maximum download size limit.")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(cfg.tasks_jsonl_path, arcname="tasks/tasks.jsonl")
        if cfg.validation_report_path.is_file():
            zf.write(cfg.validation_report_path, arcname="exports/validation_report.json")
        if cfg.summary_json_path.is_file():
            zf.write(cfg.summary_json_path, arcname="results/summary.json")
        for t in state.tasks:
            img_p = cfg.images_dir / t.image_filename
            if img_p.is_file():
                zf.write(img_p, arcname=f"images/{t.image_filename}")

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={
            "Content-Disposition": 'attachment; filename="pixelproof-dataset.zip"',
            "Cache-Control": "public, max-age=3600",
        },
    )
