import hashlib
import pytest
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from jose import jwt

from app.core.config import get_settings
from app.core.security import decode_token


async def _register_and_login(async_client, email: str, password: str = "secret123"):
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    login = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    return login.json()


@pytest.mark.asyncio
async def test_refresh_returns_new_access_token(async_client):
    tokens = await _register_and_login(async_client, "refresh1@example.com")

    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["access_token"] != tokens["access_token"]


@pytest.mark.asyncio
async def test_refresh_returns_new_refresh_token_with_rotation(async_client):
    tokens = await _register_and_login(async_client, "refresh2@example.com")

    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )

    data = response.json()
    assert "refresh_token" in data
    assert data["refresh_token"] != tokens["refresh_token"]


@pytest.mark.asyncio
async def test_old_refresh_token_revoked_after_rotation(async_client, refresh_tokens_repo):
    tokens = await _register_and_login(async_client, "refresh3@example.com")
    old_refresh = tokens["refresh_token"]
    old_hash = hashlib.sha256(old_refresh.encode()).hexdigest()

    await async_client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh},
    )

    stored = await refresh_tokens_repo.get_by_token_hash(old_hash)
    assert stored is not None
    assert stored.revoked_at is not None


@pytest.mark.asyncio
async def test_new_refresh_token_stored_only_as_hash(async_client, refresh_tokens_repo):
    tokens = await _register_and_login(async_client, "refresh4@example.com")

    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    new_refresh = response.json()["refresh_token"]
    new_hash = hashlib.sha256(new_refresh.encode()).hexdigest()

    stored = await refresh_tokens_repo.get_by_token_hash(new_hash)
    assert stored is not None
    assert stored.token_hash != new_refresh


@pytest.mark.asyncio
async def test_reused_old_refresh_token_returns_401(async_client):
    tokens = await _register_and_login(async_client, "refresh5@example.com")
    old_refresh = tokens["refresh_token"]

    first = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert first.status_code == 200

    second = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert second.status_code == 401


@pytest.mark.asyncio
async def test_expired_refresh_token_returns_401(
    async_client, refresh_tokens_repo, test_settings, user_factory
):
    user = await user_factory()
    expired_token = jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role,
            "iat": int((datetime.now(UTC) - timedelta(days=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(days=1)).timestamp()),
        },
        test_settings.jwt.secret_key,
        algorithm=test_settings.jwt.algorithm,
    )
    token_hash = hashlib.sha256(expired_token.encode()).hexdigest()
    await refresh_tokens_repo.create(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )

    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": expired_token},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_revoked_refresh_token_returns_401(async_client, refresh_tokens_repo, user_factory):
    user = await user_factory()
    refresh_token = jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role,
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(days=7)).timestamp()),
        },
        get_settings().jwt.secret_key,
        algorithm=get_settings().jwt.algorithm,
    )
    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    token = await refresh_tokens_repo.create(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    await refresh_tokens_repo.revoke(token)

    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_garbage_refresh_token_returns_401(async_client):
    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": "garbage-token"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refreshed_access_token_preserves_sub_and_role(async_client):
    tokens = await _register_and_login(async_client, "refresh6@example.com")
    original_payload = decode_token(tokens["access_token"])

    response = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    new_payload = decode_token(response.json()["access_token"])

    assert new_payload["sub"] == original_payload["sub"]
    assert new_payload["role"] == original_payload["role"]


@pytest.mark.asyncio
async def test_refresh_rotation_flow(async_client):
    tokens = await _register_and_login(async_client, "refresh-flow@example.com")
    old_refresh = tokens["refresh_token"]

    refreshed = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()

    reuse = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert reuse.status_code == 401

    me = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert me.status_code == 200
