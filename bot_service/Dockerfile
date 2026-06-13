FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/bot_service

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=bot_service/uv.lock,target=uv.lock \
    --mount=type=bind,source=bot_service/pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=common/pyproject.toml,target=../common/pyproject.toml \
    --mount=type=bind,source=common/structlog_config.py,target=../common/structlog_config.py \
    uv sync --locked --no-install-project --no-dev

COPY bot_service/ /app/bot_service/
COPY common/ /app/common/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev


FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 999 nonroot \
 && useradd --system --uid 999 --gid 999 --create-home nonroot

WORKDIR /app/bot_service

COPY --from=builder --chown=nonroot:nonroot /app/bot_service /app/bot_service

ENV PATH="/app/bot_service/.venv/bin:$PATH" \
    PYTHONPATH="/app/bot_service" \
    PYTHONUNBUFFERED=1

USER nonroot

EXPOSE 8001

CMD ["python", "serve.py"]
