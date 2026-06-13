import time
from collections.abc import Awaitable, Callable

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

log = structlog.get_logger(__name__).bind(module=__name__, service="bot-service")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start_time = time.perf_counter()
        correlation_id = getattr(request.state, "correlation_id", None)

        log.info(
            "request.started",
            method=request.method,
            path=request.url.path,
            query=str(request.url.query) if request.url.query else "",
            client_ip=request.client.host if request.client else None,
            correlation_id=correlation_id,
        )

        try:
            response: Response = await call_next(request)
        except Exception as e:
            process_time = time.perf_counter() - start_time
            log.exception(
                "request.failed",
                method=request.method,
                path=request.url.path,
                process_time_ms=int(process_time * 1000),
                correlation_id=correlation_id,
                error=str(e),
            )
            raise

        process_time = time.perf_counter() - start_time

        log.info(
            "request.finished",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            process_time_ms=int(process_time * 1000),
            correlation_id=correlation_id,
        )

        return response
