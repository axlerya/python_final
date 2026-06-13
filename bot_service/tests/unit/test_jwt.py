from pathlib import Path
from uuid import UUID

import pytest
from jose import jwt

import app.core.jwt as jwt_module
from app.core.jwt import (
    InvalidTokenError,
    PermissionDeniedError,
    TokenExpiredError,
    decode_and_validate,
    get_role,
    get_sub,
    require_role,
)


def test_decode_and_validate_accepts_valid_jwt(valid_jwt):
    payload = decode_and_validate(valid_jwt)
    assert "sub" in payload
    assert "role" in payload


def test_decode_and_validate_verifies_signature(jwt_with_wrong_secret):
    with pytest.raises(InvalidTokenError):
        decode_and_validate(jwt_with_wrong_secret)


def test_decode_and_validate_verifies_exp(expired_jwt):
    with pytest.raises(TokenExpiredError):
        decode_and_validate(expired_jwt)


def test_decode_and_validate_requires_sub(valid_jwt):
    payload = decode_and_validate(valid_jwt)
    assert "sub" in payload


def test_sub_must_be_valid_uuid(valid_jwt):
    payload = decode_and_validate(valid_jwt)
    UUID(payload["sub"])


def test_decode_and_validate_requires_role(valid_jwt):
    payload = decode_and_validate(valid_jwt)
    assert payload["role"] == "user"


def test_token_without_sub_fails(jwt_without_sub):
    with pytest.raises(InvalidTokenError):
        decode_and_validate(jwt_without_sub)


def test_token_with_invalid_uuid_sub_fails_on_get_sub(jwt_with_invalid_uuid_sub):
    payload = decode_and_validate(jwt_with_invalid_uuid_sub)
    with pytest.raises(InvalidTokenError):
        get_sub(payload)


def test_token_without_role_fails(test_settings):
    token = jwt.encode(
        {
            "sub": "550e8400-e29b-41d4-a716-446655440000",
            "iat": 1,
            "exp": 9999999999,
        },
        test_settings.jwt.secret_key,
        algorithm=test_settings.jwt.algorithm,
    )
    with pytest.raises(InvalidTokenError):
        decode_and_validate(token)


def test_expired_token_fails(expired_jwt):
    with pytest.raises(TokenExpiredError):
        decode_and_validate(expired_jwt)


def test_garbage_string_fails(invalid_jwt):
    with pytest.raises(InvalidTokenError):
        decode_and_validate(invalid_jwt)


def test_wrong_secret_fails(jwt_with_wrong_secret):
    with pytest.raises(InvalidTokenError):
        decode_and_validate(jwt_with_wrong_secret)


def test_bot_service_has_no_create_access_token():
    assert not hasattr(jwt_module, "create_access_token")


def test_bot_service_has_no_create_refresh_token():
    assert not hasattr(jwt_module, "create_refresh_token")


def test_get_role_returns_role(valid_jwt):
    payload = decode_and_validate(valid_jwt)
    assert get_role(payload) == "user"


def test_require_role_raises_for_wrong_role(valid_jwt):
    payload = decode_and_validate(valid_jwt)
    with pytest.raises(PermissionDeniedError):
        require_role(payload, "admin")


def test_bot_service_has_no_sqlalchemy_models():
    app_dir = Path(__file__).resolve().parents[2] / "app"
    for path in app_dir.rglob("*.py"):
        if "tests" in path.parts:
            continue
        source = path.read_text(encoding="utf-8")
        assert "sqlalchemy.orm" not in source
        assert "DeclarativeBase" not in source


def test_bot_service_has_no_create_access_token_anywhere():
    app_dir = Path(__file__).resolve().parents[2] / "app"
    for path in app_dir.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "def create_access_token" not in source
        assert "def create_refresh_token" not in source
