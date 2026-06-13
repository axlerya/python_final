from app.core.logging import configure_logging, get_uvicorn_log_config

configure_logging()

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        log_config=get_uvicorn_log_config(),
    )
