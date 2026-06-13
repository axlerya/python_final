import hashlib
from uuid import UUID

import pytest
from jose import jwt

from app.core.security import decode_token


@pytest.mark.asyncio
async def test_login_returns_access_token(async_client):
    email = "login@example.com"
    password = "secret123"
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )

    response = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_returns_refresh_token(async_client):
    email = "refresh-login@example.com"
    password = "secret123"
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )

    response = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )

    data = response.json()
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_access_token_contains_sub_and_role(async_client):
    email = "claims@example.com"
    password = "secret123"
    register = await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    user_id = register.json()["id"]

    login = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    access_token = login.json()["access_token"]
    payload = decode_token(access_token)

    assert payload["sub"] == user_id
    assert payload["role"] == "user"
    UUID(payload["sub"])


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(async_client):
    email = "wrong-pass@example.com"
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": "secret123"},
    )

    response = await async_client.post(
        "/auth/login",
        data={"username": email, "password": "wrong-password"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_unknown_email_returns_401(async_client):
    response = await async_client.post(
        "/auth/login",
        data={"username": "unknown@example.com", "password": "secret123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_does_not_return_password_hash(async_client):
    email = "nohash@example.com"
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": "secret123"},
    )

    response = await async_client.post(
        "/auth/login",
        data={"username": email, "password": "secret123"},
    )
    assert "password_hash" not in response.text


@pytest.mark.asyncio
async def test_refresh_token_stored_only_as_hash(async_client, refresh_tokens_repo):
    email = "hashstore@example.com"
    password = "secret123"
    await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )

    login = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    refresh_token = login.json()["refresh_token"]
    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()

    stored = await refresh_tokens_repo.get_by_token_hash(token_hash)
    assert stored is not None
    assert stored.token_hash == token_hash
    assert stored.token_hash != refresh_token
