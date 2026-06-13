from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.exceptions import BaseHTTPException
from app.schemas.error import ErrorResponse

app = FastAPI(title="Auth Service")
app.include_router(api_router)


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
