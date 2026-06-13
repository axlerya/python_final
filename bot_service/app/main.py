from __future__ import annotations

from fastapi import FastAPI

from app.core.config import settings
from app.core.logging import configure_logging
from app.core.middleware import setup_middlewares

configure_logging()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        docs_url=None,
        redoc_url=None,
    )

    setup_middlewares(app)

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.env}

    return app


app = create_app()
