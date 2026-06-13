from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import BaseHTTPException
from app.core.logging import configure_logging
from app.core.middleware import setup_middlewares
from app.db.session import engine
from app.schemas.error import ErrorResponse
from app.docs.scalar import setup_scalar

configure_logging()


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    import app.db.models  # noqa: F401 — register ORM models

    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        lifespan=_lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_tags=[
            {
                "name": "auth",
                "description": (
                    "**POST /auth/register** — регистрация пользователя. "
                    "**POST /auth/login** — вход (OAuth2 form), возвращает "
                    "**access_token** и **refresh_token**. "
                    "**POST /auth/refresh** — обновление пары токенов по "
                    "**refresh_token** (ротация). "
                    "**GET /auth/me** — профиль текущего пользователя "
                    "(заголовок `Authorization: Bearer <access_token>`)."
                ),
            },
        ],
    )

    setup_middlewares(app)
    app.include_router(api_router)
    setup_scalar(app)

    @app.exception_handler(BaseHTTPException)
    async def base_http_exception_handler(
        request: Request,
        exc: BaseHTTPException,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error=exc.error,
                detail=exc.detail,
            ).model_dump(),
        )

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.env}

    return app


app = create_app()
