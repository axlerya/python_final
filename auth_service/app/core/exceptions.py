class AuthServiceError(Exception):
    """Base exception for auth service business logic."""


class UserAlreadyExistsError(AuthServiceError):
    pass


class InvalidCredentialsError(AuthServiceError):
    pass


class UserNotFoundError(AuthServiceError):
    pass


class TokenValidationError(AuthServiceError):
    """Raised when JWT signature or lifetime validation fails."""
