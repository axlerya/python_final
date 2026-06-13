FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    python3-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace/migrations

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=migrations/uv.lock,target=uv.lock \
    --mount=type=bind,source=migrations/pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=auth_service/pyproject.toml,target=../auth_service/pyproject.toml \
    --mount=type=bind,source=common/pyproject.toml,target=../common/pyproject.toml \
    --mount=type=bind,source=common/structlog_config.py,target=../common/structlog_config.py \
    uv sync --locked --no-install-project --no-dev

COPY migrations/ /workspace/migrations/
COPY auth_service/ /workspace/auth_service/
COPY common/ /workspace/common/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev


FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 999 nonroot \
 && useradd --system --uid 999 --gid 999 --create-home nonroot

WORKDIR /workspace/migrations

COPY --from=builder --chown=nonroot:nonroot /workspace /workspace

ENV PATH="/workspace/migrations/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER nonroot

CMD ["sh", "-c", "alembic upgrade head && exec tail -f /dev/null"]
