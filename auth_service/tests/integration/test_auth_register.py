from uuid import UUID

import pytest


@pytest.mark.asyncio
async def test_register_creates_user(async_client):
    response = await async_client.post(
        "/auth/register",
        json={"email": "newuser@example.com", "password": "secret123"},
    )

    assert response.status_code == 201
    data = response.json()
    assert "password_hash" not in data
    UUID(data["id"])
    assert data["email"] == "newuser@example.com"
    assert data["role"] == "user"
    assert "created_at" in data


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_409(async_client):
    payload = {"email": "dup@example.com", "password": "secret123"}
    first = await async_client.post("/auth/register", json=payload)
    assert first.status_code == 201

    second = await async_client.post("/auth/register", json=payload)
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_register_invalid_email_returns_422(async_client):
    response = await async_client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "secret123"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_short_password_returns_422(async_client):
    response = await async_client.post(
        "/auth/register",
        json={"email": "short@example.com", "password": "123"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_login_me_flow(async_client):
    email = "flow@example.com"
    password = "secret123"

    register = await async_client.post(
        "/auth/register",
        json={"email": email, "password": password},
    )
    assert register.status_code == 201
    assert "password_hash" not in register.json()

    login = await async_client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    assert login.status_code == 200
    tokens = login.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens

    me = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    me_data = me.json()
    assert me_data["email"] == email
    assert "password_hash" not in me_data
