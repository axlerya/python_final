import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.config import get_settings
from app.core.exceptions import (
    InvalidCredentialsError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User
from app.repositories.refresh_tokens import RefreshTokenRepository
from app.repositories.users import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenPairResponse


class AuthUseCase:
    def __init__(
        self,
        users: UserRepository,
        refresh_tokens: RefreshTokenRepository,
    ) -> None:
        self._users = users
        self._refresh_tokens = refresh_tokens

    async def register(self, data: RegisterRequest) -> User:
        existing_user = await self._users.get_by_email(data.email)
        if existing_user is not None:
            raise UserAlreadyExistsError("User with this email already exists")

        user = await self._users.create(
            email=data.email,
            password_hash=hash_password(data.password),
        )
        return user

    async def login(self, data: LoginRequest) -> TokenPairResponse:
        user = await self._users.get_by_email(data.email)
        if user is None or not verify_password(data.password, user.password_hash):
            raise InvalidCredentialsError("Invalid email or password")

        access_token = create_access_token(sub=str(user.id), role=user.role)
        refresh_token = await self._issue_refresh_token(user.id)

        return TokenPairResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def me(self, user_id: UUID) -> User:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError("User not found")
        return user

    async def _issue_refresh_token(self, user_id: UUID) -> str:
        settings = get_settings()
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires_at = datetime.now(UTC) + timedelta(
            days=settings.jwt.refresh_token_expire_days
        )

        await self._refresh_tokens.create(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        return raw_token
