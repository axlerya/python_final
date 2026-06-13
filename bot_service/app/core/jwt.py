from typing import Any
from uuid import UUID

from jose import ExpiredSignatureError, JWTError, jwt

from app.core.config import get_settings


class InvalidTokenError(ValueError):
    default_detail = "Недействительный токен."

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(detail or self.default_detail)


class TokenExpiredError(InvalidTokenError):
    default_detail = "Срок действия токена истёк."


class PermissionDeniedError(InvalidTokenError):
    default_detail = "Недостаточно прав."


def decode_and_validate(token: str) -> dict[str, Any]:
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


def get_sub(payload: dict[str, Any]) -> UUID:
    try:
        return UUID(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError() from exc


def get_role(payload: dict[str, Any]) -> str:
    role = payload.get("role")
    if not isinstance(role, str) or not role:
        raise InvalidTokenError()
    return role


def require_role(payload: dict[str, Any], role: str) -> None:
    if get_role(payload) != role:
        raise PermissionDeniedError()
