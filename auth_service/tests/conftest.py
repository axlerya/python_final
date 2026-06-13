from __future__ import annotations

import hashlib
import os
from collections.abc import AsyncGenerator
from datetime import timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.api.deps import get_auth_uc
from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_password
from app.db.models import User
from app.main import create_app
from app.usecases.auth import AuthUseCase
from tests.fakes import InMemoryRefreshTokenRepository, InMemoryUserRepository


def _apply_test_env() -> None:
    os.environ["JWT__SECRET_KEY"] = "test-secret-key-at-least-32-chars-long"
    os.environ["JWT__ALGORITHM"] = "HS256"
    os.environ["JWT__ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"
    os.environ["JWT__REFRESH_TOKEN_EXPIRE_DAYS"] = "14"


@pytest.fixture(scope="session", autouse=True)
def _session_test_env() -> None:
    _apply_test_env()
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _reset_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def test_settings():
    """Isolated settings backed by safe test env vars (never production .env)."""
    return get_settings()


@pytest.fixture
def users_repo() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def refresh_tokens_repo(users_repo) -> InMemoryRefreshTokenRepository:
    return InMemoryRefreshTokenRepository(users_repo)


@pytest_asyncio.fixture
async def app(users_repo, refresh_tokens_repo):
    application = create_app()

    def override_get_auth_uc() -> AuthUseCase:
        return AuthUseCase(users=users_repo, refresh_tokens=refresh_tokens_repo)

    application.dependency_overrides[get_auth_uc] = override_get_auth_uc
    yield application
    application.dependency_overrides.clear()


@pytest_asyncio.fixture
async def async_client(app) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def user_factory(users_repo):
    async def _create_user(
        *,
        email: str | None = None,
        password: str = "secret123",
        role: str = "user",
    ) -> User:
        return await users_repo.create(
            email=email or f"user-{uuid4()}@example.com",
            password_hash=hash_password(password),
            role=role,
        )

    return _create_user


@pytest.fixture
def token_factory(test_settings):
    def _create_access_token(
        *,
        sub: str | None = None,
        role: str = "user",
        expires_delta: timedelta | None = None,
    ) -> str:
        return create_access_token(
            sub=sub or str(uuid4()),
            role=role,
            expires_delta=expires_delta,
        )

    return _create_access_token


@pytest.fixture
def refresh_token_factory(test_settings):
    def _create_refresh_token(
        *,
        sub: str | None = None,
        role: str = "user",
        expires_delta: timedelta | None = None,
    ) -> str:
        return create_refresh_token(
            sub=sub or str(uuid4()),
            role=role,
            expires_delta=expires_delta,
        )

    return _create_refresh_token


@pytest.fixture
def refresh_token_hash_factory():
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    return _hash
