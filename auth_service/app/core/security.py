from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import bcrypt
from jose import ExpiredSignatureError, JWTError, jwt

from app.core.config import get_settings
from app.core.exceptions import InvalidTokenError, TokenExpiredError


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())


def _create_token(
    *,
    sub: str,
    role: str,
    expires_delta: timedelta,
) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + expires_delta

    payload = {
        "sub": sub,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": str(uuid4()),
    }

    return jwt.encode(
        payload,
        settings.jwt.secret_key,
        algorithm=settings.jwt.algorithm,
    )


def create_access_token(
    *,
    sub: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    return _create_token(
        sub=sub,
        role=role,
        expires_delta=expires_delta
        or timedelta(minutes=settings.jwt.access_token_expire_minutes),
    )


def create_refresh_token(
    *,
    sub: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    settings = get_settings()
    return _create_token(
        sub=sub,
        role=role,
        expires_delta=expires_delta
        or timedelta(days=settings.jwt.refresh_token_expire_days),
    )


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()

    try:
        payload = jwt.decode(
            token,
            settings.jwt.secret_key,
            algorithms=[settings.jwt.algorithm],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "require_exp": True,
                "require_sub": True,
                "require_iat": True,
            },
        )
    except ExpiredSignatureError as exc:
        raise TokenExpiredError() from exc
    except JWTError as exc:
        raise InvalidTokenError() from exc

    if "role" not in payload:
        raise InvalidTokenError()

    return payload
