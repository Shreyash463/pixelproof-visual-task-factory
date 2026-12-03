"""FastAPI application factory serving typed API endpoints and built frontend."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from pixelproof import __version__
from pixelproof.api.routes import dataset, health, lab, results, tasks
from pixelproof.api.security import SecurityHeadersMiddleware
from pixelproof.api.state import AppState
from pixelproof.config import AppConfig, get_config


def create_app(cfg: AppConfig | None = None) -> FastAPI:
    """Create and configure the PixelProof FastAPI application."""
    config = cfg or get_config()
    app = FastAPI(
        title="PixelProof API",
        description="Synthetic charts. Provable answers. Real model failures.",
        version=__version__,
    )

    app.state.pp = AppState(config=config)

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.exception_handler(Exception)
    async def safe_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )

    app.include_router(health.router)
    app.include_router(tasks.router)
    app.include_router(results.router)
    app.include_router(lab.router)
    app.include_router(dataset.router)

    dist_dir = config.frontend_dist_dir
    if dist_dir.is_dir():
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/", include_in_schema=False)
        def serve_index() -> FileResponse:
            return FileResponse(
                dist_dir / "index.html",
                headers={"Cache-Control": "no-cache"},
            )

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa_fallback(full_path: str) -> FileResponse:
            if full_path.startswith("api/"):
                return JSONResponse(status_code=404, content={"detail": "Not found."})  # type: ignore[return-value]
            candidate = (dist_dir / full_path).resolve()
            if candidate.is_file() and str(candidate).startswith(str(dist_dir.resolve())):
                return FileResponse(candidate, headers={"Cache-Control": "public, max-age=86400"})
            return FileResponse(dist_dir / "index.html", headers={"Cache-Control": "no-cache"})

    return app
