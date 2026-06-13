from __future__ import annotations

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.core.config import settings
from app.core.middlewares.correlation_id import CorrelationIdMiddleware
from app.core.middlewares.request_logging import RequestLoggingMiddleware


def _setup_cors(app: FastAPI) -> None:
    raw = (settings.cors_origins or "").strip()
    if not raw:
        return
    if raw == "*":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=False,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        return

    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    if not origins:
        return

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


def setup_middlewares(app: FastAPI) -> None:
    _setup_cors(app)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
