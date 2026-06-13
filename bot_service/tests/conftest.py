"""Shared pytest fixtures for bot_service tests (no external services)."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import fakeredis
import pytest
from jose import jwt

# Must be set before importing app modules (Settings is instantiated at import time).
os.environ.setdefault("BOT__TOKEN", "0000000000:FAKE-TELEGRAM-BOT-TOKEN-FOR-TESTS")
os.environ.setdefault("JWT__SECRET_KEY", "test-secret-key-at-least-32-chars-long")
os.environ.setdefault("JWT__ALGORITHM", "HS256")
os.environ.setdefault("AUTH_SERVICE__URL", "http://auth.test")
os.environ.setdefault("REDIS__URL", "redis://fake/0")
os.environ.setdefault("RABBITMQ__URL", "amqp://fake//")
os.environ.setdefault("OPENROUTER__API_KEY", "test-openrouter-key")
os.environ.setdefault("OPENROUTER__BASE_URL", "https://openrouter.ai/api/v1")
os.environ.setdefault("OPENROUTER__MODEL", "openai/gpt-4o-mini")

from app.core.config import get_settings
from app.infra import redis as redis_module


def _apply_test_env() -> None:
    os.environ["BOT__TOKEN"] = "0000000000:FAKE-TELEGRAM-BOT-TOKEN-FOR-TESTS"
    os.environ["JWT__SECRET_KEY"] = "test-secret-key-at-least-32-chars-long"
    os.environ["JWT__ALGORITHM"] = "HS256"
    os.environ["AUTH_SERVICE__URL"] = "http://auth.test"
    os.environ["REDIS__URL"] = "redis://fake/0"
    os.environ["RABBITMQ__URL"] = "amqp://fake//"
    os.environ["OPENROUTER__API_KEY"] = "test-openrouter-key"
    os.environ["OPENROUTER__BASE_URL"] = "https://openrouter.ai/api/v1"
    os.environ["OPENROUTER__MODEL"] = "openai/gpt-4o-mini"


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


@pytest.fixture(autouse=True)
def _mock_redis(mocker, fake_redis, fake_sync_redis):
    """Route all Redis access to in-memory fakes; never connect to a real server."""
    redis_module._redis_client = None
    redis_module._sync_redis_client = None
    mocker.patch("app.bot.handlers.get_redis", return_value=fake_redis)
    mocker.patch("app.infra.redis.get_redis", return_value=fake_redis)
    mocker.patch("app.infra.redis.get_sync_redis", return_value=fake_sync_redis)
    mocker.patch("app.tasks.llm_tasks.get_sync_redis", return_value=fake_sync_redis)
    yield
    redis_module._redis_client = None
    redis_module._sync_redis_client = None


@pytest.fixture
def test_settings(monkeypatch: pytest.MonkeyPatch):
    """Safe fake settings; never uses production secrets."""
    _apply_test_env()
    get_settings.cache_clear()
    return get_settings()


def _encode_jwt(
    test_settings,
    *,
    sub: str | None = None,
    role: str = "user",
    expires_delta: timedelta | None = None,
    omit_sub: bool = False,
    omit_role: bool = False,
    secret: str | None = None,
) -> str:
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(hours=1))
    payload: dict = {
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if not omit_sub:
        payload["sub"] = sub or str(uuid4())
    if not omit_role:
        payload["role"] = role
    return jwt.encode(
        payload,
        secret or test_settings.jwt.secret_key,
        algorithm=test_settings.jwt.algorithm,
    )


@pytest.fixture
def valid_jwt(test_settings) -> str:
    return _encode_jwt(test_settings)


@pytest.fixture
def expired_jwt(test_settings) -> str:
    return _encode_jwt(test_settings, expires_delta=timedelta(hours=-1))


@pytest.fixture
def invalid_jwt() -> str:
    return "not.a.valid.jwt.token"


@pytest.fixture
def jwt_without_sub(test_settings) -> str:
    return _encode_jwt(test_settings, omit_sub=True)


@pytest.fixture
def jwt_with_invalid_uuid_sub(test_settings) -> str:
    return _encode_jwt(test_settings, sub="not-a-uuid")


@pytest.fixture
def jwt_with_wrong_secret(test_settings) -> str:
    return _encode_jwt(test_settings, secret="wrong-secret-key-at-least-32-chars")


@pytest.fixture
def fake_redis():
    return fakeredis.aioredis.FakeRedis(decode_responses=True)


@pytest.fixture
def fake_sync_redis():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture
def fake_telegram_user():
    class FakeUser:
        id = 12345

    return FakeUser()


@pytest.fixture
def fake_message(mocker, fake_telegram_user):
    message = mocker.MagicMock()
    message.from_user = fake_telegram_user
    message.chat.id = 67890
    message.text = "Hello LLM"
    message.answer = mocker.AsyncMock()
    return message


@pytest.fixture
def mock_message_answer(fake_message):
    return fake_message.answer


@pytest.fixture
def mock_enqueue_llm_request(mocker):
    mock = mocker.patch(
        "app.bot.handlers.enqueue_llm_request",
        return_value="celery-task-id-123",
    )
    return mock


@pytest.fixture
def mock_openrouter(mocker):
    return mocker.patch(
        "app.services.openrouter_client.ChatOpenRouter",
    )


@pytest.fixture
def mock_bot_send_message(mocker):
    return mocker.patch("app.tasks.llm_tasks._send_telegram_message")
