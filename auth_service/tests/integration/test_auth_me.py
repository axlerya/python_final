from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from jose import jwt

from app.core.config import get_settings


@pytest.mark.asyncio
async def test_me_returns_user_with_valid_token(async_client):
    email = "me@example.com"
    password = "secret123"
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    login = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    access_token = login.json()["access_token"]

    response = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == email
    assert "role" in data
    assert "created_at" in data
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_me_without_authorization_returns_401(async_client):
    response = await async_client.get("/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_garbage_token_returns_401(async_client):
    response = await async_client.get(
        "/auth/me",
        headers={"Authorization": "Bearer garbage.token.value"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_expired_token_returns_401(async_client, test_settings):
    settings = test_settings
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "role": "user",
            "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
        },
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm,
    )

    response = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_non_uuid_sub_returns_401(async_client, test_settings):
    settings = test_settings
    token = jwt.encode(
        {
            "sub": "not-a-uuid",
            "role": "user",
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm,
    )

    response = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_nonexistent_user_returns_404(async_client, test_settings):
    settings = test_settings
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "role": "user",
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm,
    )

    response = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 404
