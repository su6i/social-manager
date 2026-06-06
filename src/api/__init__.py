"""FastAPI application factory with CORS configured from day one."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import download as download_routes


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Social Manager API",
        description="Unified API for managing social network content",
        version="0.1.0",
    )

    # CORS — configured from day one per 060-multi-interface.md
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "chrome-extension://*",
            "http://localhost:*",
            "http://127.0.0.1:*",
        ],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers
    app.include_router(download_routes.router, prefix="/api/v1")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
