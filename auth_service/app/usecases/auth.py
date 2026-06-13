import hashlib
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.config import get_settings
from app.core.exceptions import (
    InvalidCredentialsError,
    InvalidTokenError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.models import User
from app.repositories.refresh_tokens import RefreshTokenRepository
from app.repositories.users import UserRepository
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPairResponse,
)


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
            raise UserAlreadyExistsError()

        user = await self._users.create(
            email=data.email,
            password_hash=hash_password(data.password),
        )
        return user

    async def login(self, data: LoginRequest) -> TokenPairResponse:
        user = await self._users.get_by_email(data.email)
        if user is None or not verify_password(data.password, user.password_hash):
            raise InvalidCredentialsError()

        access_token = create_access_token(sub=str(user.id), role=user.role)
        refresh_token = await self._issue_refresh_token(user.id, user.role)

        return TokenPairResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def me(self, user_id: UUID) -> User:
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        return user

    async def refresh(self, data: RefreshRequest) -> TokenPairResponse:
        payload = decode_token(data.refresh_token)

        try:
            user_id = UUID(payload["sub"])
        except (KeyError, TypeError, ValueError) as exc:
            raise InvalidTokenError(
                "Недействительный или истёкший refresh-токен."
            ) from exc

        token_hash = hashlib.sha256(data.refresh_token.encode()).hexdigest()
        stored_token = await self._refresh_tokens.get_active_by_token_hash(
            token_hash,
            with_user=True,
        )
        if (
            stored_token is None
            or stored_token.user is None
            or stored_token.user_id != user_id
        ):
            raise InvalidTokenError("Недействительный или истёкший refresh-токен.")

        user = stored_token.user
        await self._refresh_tokens.revoke(stored_token)

        access_token = create_access_token(sub=str(user.id), role=user.role)
        refresh_token = await self._issue_refresh_token(user.id, user.role)

        return TokenPairResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def _issue_refresh_token(self, user_id: UUID, role: str) -> str:
        settings = get_settings()
        refresh_token = create_refresh_token(sub=str(user_id), role=role)
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        expires_at = datetime.now(UTC) + timedelta(
            days=settings.jwt.refresh_token_expire_days
        )

        await self._refresh_tokens.create(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        return refresh_token
