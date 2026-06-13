from __future__ import annotations

from app.core.config import settings

_configured = False


def configure_logging() -> None:
    global _configured
    if _configured:
        return

    from structlog_config import setup_logging

    setup_logging(
        dev_mode=settings.dev.mode,
        service_name="auth-service",
    )
    _configured = True


def get_uvicorn_log_config() -> dict[str, object]:
    from structlog_config import build_uvicorn_log_config

    return build_uvicorn_log_config()
