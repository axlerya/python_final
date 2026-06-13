from fastapi import HTTPException


class BaseHTTPException(HTTPException):
    status_code: int = 500
    error: str = "internal_error"
    default_detail: str = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(
            status_code=self.status_code,
            detail=detail or self.default_detail,
        )


class UserAlreadyExistsError(BaseHTTPException):
    status_code = 409
    error = "user_already_exists"
    default_detail = "Пользователь с таким email уже существует."


class InvalidCredentialsError(BaseHTTPException):
    status_code = 401
    error = "invalid_credentials"
    default_detail = "Неверный email или пароль."


class InvalidTokenError(BaseHTTPException):
    status_code = 401
    error = "invalid_token"
    default_detail = "Недействительный токен."


class TokenExpiredError(BaseHTTPException):
    status_code = 401
    error = "token_expired"
    default_detail = "Срок действия токена истёк."


class UserNotFoundError(BaseHTTPException):
    status_code = 404
    error = "user_not_found"
    default_detail = "Пользователь не найден."


class PermissionDeniedError(BaseHTTPException):
    status_code = 403
    error = "permission_denied"
    default_detail = "Недостаточно прав."
