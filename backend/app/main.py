from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .routers.analyze import router as analyze_router


BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = (BASE_DIR / ".." / ".." / "frontend").resolve()


def create_app() -> FastAPI:
    app = FastAPI(
        title="VoiceOps AI",
        version="0.1.0",
        description="Analyze Cisco CUBE/UC logs and suggest fixes.",
    )

    # CORS (set CORS_ORIGINS to a comma-separated list, or '*' for any)
    cors_origins = os.getenv("CORS_ORIGINS", "*")
    if cors_origins.strip() == "*":
        allow_origins = ["*"]
    else:
        allow_origins = [o.strip() for o in cors_origins.split(",") if o.strip()]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(analyze_router, prefix="/api")

    # Optional: serve the frontend UI from the same process
    static_dir = FRONTEND_DIR / "static"
    index_html = FRONTEND_DIR / "index.html"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", include_in_schema=False)
    def root():
        if index_html.exists():
            return FileResponse(str(index_html))
        return {"ok": True, "message": "VoiceOps AI backend running"}

    return app


app = create_app()
