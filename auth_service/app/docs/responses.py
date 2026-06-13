from __future__ import annotations

from fastapi import status

from app.schemas.error import ErrorResponse


def response_error(status_code: int, error: str, message: str) -> dict:
    return {
        status_code: {
            "model": ErrorResponse,
            "description": message,
            "content": {
                "application/json": {
                    "examples": {
                        "default": {
                            "summary": message,
                            "value": {"error": error, "detail": message},
                        }
                    }
                }
            },
        }
    }


def merge_responses(*responses: dict) -> dict:
    merged: dict = {}
    for response in responses:
        for status_code, spec in response.items():
            if status_code not in merged:
                merged[status_code] = spec
                continue

            existing_examples = (
                merged[status_code]
                .get("content", {})
                .get("application/json", {})
                .get("examples", {})
            )
            new_examples = (
                spec.get("content", {}).get("application/json", {}).get("examples", {})
            )
            existing_examples.update(new_examples)
    return merged


user_already_exists_response = response_error(
    status.HTTP_409_CONFLICT,
    "user_already_exists",
    "Пользователь с таким email уже существует.",
)

invalid_credentials_response = response_error(
    status.HTTP_401_UNAUTHORIZED,
    "invalid_credentials",
    "Неверный email или пароль.",
)

invalid_token_response = response_error(
    status.HTTP_401_UNAUTHORIZED,
    "invalid_token",
    "Недействительный токен.",
)

token_expired_response = response_error(
    status.HTTP_401_UNAUTHORIZED,
    "token_expired",
    "Срок действия токена истёк.",
)

user_not_found_response = response_error(
    status.HTTP_404_NOT_FOUND,
    "user_not_found",
    "Пользователь не найден.",
)

permission_denied_response = response_error(
    status.HTTP_403_FORBIDDEN,
    "permission_denied",
    "Недостаточно прав.",
)

register_responses = {
    **user_already_exists_response,
}

login_responses = {
    **invalid_credentials_response,
}

refresh_responses = merge_responses(
    invalid_token_response,
    token_expired_response,
)

me_responses = merge_responses(
    invalid_token_response,
    token_expired_response,
    user_not_found_response,
)
