"""In-memory repository fakes for tests (no PostgreSQL)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.db.models import RefreshToken, User


class InMemoryUserRepository:
    def __init__(self) -> None:
        self._by_id: dict[UUID, User] = {}
        self._by_email: dict[str, User] = {}

    async def get_by_id(self, user_id: UUID) -> User | None:
        return self._by_id.get(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return self._by_email.get(email)

    async def create(
        self,
        *,
        email: str,
        password_hash: str,
        role: str = "user",
    ) -> User:
        user = User(
            id=uuid4(),
            email=email,
            password_hash=password_hash,
            role=role,
        )
        user.created_at = datetime.now(UTC)
        self._by_id[user.id] = user
        self._by_email[email] = user
        return user


class InMemoryRefreshTokenRepository:
    def __init__(self, users: InMemoryUserRepository) -> None:
        self._users = users
        self._by_hash: dict[str, RefreshToken] = {}

    async def get_by_id(self, token_id: UUID) -> RefreshToken | None:
        for token in self._by_hash.values():
            if token.id == token_id:
                return token
        return None

    async def get_by_token_hash(
        self,
        token_hash: str,
        *,
        with_user: bool = False,
    ) -> RefreshToken | None:
        token = self._by_hash.get(token_hash)
        if token is not None and with_user:
            token.user = await self._users.get_by_id(token.user_id)
        return token

    async def get_active_by_token_hash(
        self,
        token_hash: str,
        *,
        with_user: bool = False,
        now: datetime | None = None,
    ) -> RefreshToken | None:
        token = self._by_hash.get(token_hash)
        if token is None:
            return None

        now = now or datetime.now(UTC)
        if token.revoked_at is not None or token.expires_at <= now:
            return None

        if with_user:
            token.user = await self._users.get_by_id(token.user_id)
        return token

    async def create(
        self,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        token = RefreshToken(
            id=uuid4(),
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            revoked_at=None,
        )
        token.created_at = datetime.now(UTC)
        self._by_hash[token_hash] = token
        return token

    async def revoke(self, token: RefreshToken) -> RefreshToken:
        token.revoked_at = datetime.now(UTC)
        return token

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        now = datetime.now(UTC)
        for token in self._by_hash.values():
            if token.user_id == user_id and token.revoked_at is None:
                token.revoked_at = now
