from collections.abc import AsyncGenerator
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InvalidTokenError
from app.core.security import decode_token
from app.db.models import User
from app.db.session import get_session
from app.repositories.refresh_tokens import RefreshTokenRepository
from app.repositories.users import UserRepository
from app.usecases.auth import AuthUseCase

bearer_scheme = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_session():
        yield session


DbDep = Annotated[AsyncSession, Depends(get_db)]


def get_users_repo(session: DbDep) -> UserRepository:
    return UserRepository(session)


UsersRepoDep = Annotated[UserRepository, Depends(get_users_repo)]


def _get_refresh_tokens_repo(session: DbDep) -> RefreshTokenRepository:
    return RefreshTokenRepository(session)


def get_auth_uc(
    users: UsersRepoDep,
    refresh_tokens: Annotated[
        RefreshTokenRepository, Depends(_get_refresh_tokens_repo)
    ],
) -> AuthUseCase:
    return AuthUseCase(users=users, refresh_tokens=refresh_tokens)


AuthUcDep = Annotated[AuthUseCase, Depends(get_auth_uc)]


async def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> UUID:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise InvalidTokenError()

    payload = decode_token(credentials.credentials)

    try:
        return UUID(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError() from exc


CurrentUserIdDep = Annotated[UUID, Depends(get_current_user_id)]


async def get_current_user(
    user_id: CurrentUserIdDep,
    auth_uc: AuthUcDep,
) -> User:
    return await auth_uc.me(user_id)


CurrentUserDep = Annotated[User, Depends(get_current_user)]
