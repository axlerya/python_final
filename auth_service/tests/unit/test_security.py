from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import hashlib
import pytest
from jose import jwt

from app.core.config import get_settings
from app.core.exceptions import InvalidTokenError, TokenExpiredError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_password_returns_string():
    result = hash_password("secret123")
    assert isinstance(result, str)
    assert result


def test_hash_password_does_not_return_plain_password():
    password = "secret123"
    assert hash_password(password) != password


def test_verify_password_true_for_correct_password():
    password = "secret123"
    hashed = hash_password(password)
    assert verify_password(password, hashed) is True


def test_verify_password_false_for_wrong_password():
    hashed = hash_password("secret123")
    assert verify_password("wrong-password", hashed) is False


def test_create_access_token_returns_jwt(test_settings):
    token = create_access_token(sub=str(uuid4()), role="user")
    assert isinstance(token, str)
    assert token.count(".") == 2


def test_decode_token_decodes_valid_access_token(token_factory):
    token = token_factory()
    payload = decode_token(token)
    assert isinstance(payload, dict)


def test_access_token_contains_sub(token_factory):
    sub = str(uuid4())
    token = token_factory(sub=sub)
    payload = decode_token(token)
    assert payload["sub"] == sub


def test_access_token_contains_role(token_factory):
    token = token_factory(role="admin")
    payload = decode_token(token)
    assert payload["role"] == "admin"


def test_access_token_contains_iat(token_factory):
    token = token_factory()
    payload = decode_token(token)
    assert "iat" in payload
    assert isinstance(payload["iat"], int)


def test_access_token_contains_exp(token_factory):
    token = token_factory()
    payload = decode_token(token)
    assert "exp" in payload
    assert isinstance(payload["exp"], int)


def test_sub_is_uuid_string(token_factory):
    sub = str(uuid4())
    token = token_factory(sub=sub)
    payload = decode_token(token)
    UUID(payload["sub"])


def test_decode_token_raises_on_garbage():
    with pytest.raises(InvalidTokenError):
        decode_token("not-a-jwt")


def test_decode_token_raises_on_wrong_signature(test_settings):
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "role": "user",
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        "wrong-secret-key-at-least-32-chars",
        algorithm=test_settings.jwt.algorithm,
    )
    with pytest.raises(InvalidTokenError):
        decode_token(token)


def test_decode_token_raises_on_expired_token(test_settings):
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "role": "user",
            "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
        },
        test_settings.jwt.secret_key,
        algorithm=test_settings.jwt.algorithm,
    )
    with pytest.raises(TokenExpiredError):
        decode_token(token)


def test_decode_token_raises_when_role_missing(test_settings):
    token = jwt.encode(
        {
            "sub": str(uuid4()),
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        test_settings.jwt.secret_key,
        algorithm=test_settings.jwt.algorithm,
    )
    with pytest.raises(InvalidTokenError):
        decode_token(token)


def test_create_refresh_token_returns_jwt(refresh_token_factory):
    token = refresh_token_factory()
    assert isinstance(token, str)
    assert token.count(".") == 2


def test_refresh_token_hash_not_equal_to_plain_token(refresh_token_factory):
    token = refresh_token_factory()
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    assert token_hash != token


def test_refresh_token_hash_verifies_correct_token(refresh_token_factory):
    token = refresh_token_factory()
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    assert hashlib.sha256(token.encode()).hexdigest() == token_hash


def test_refresh_token_hash_rejects_wrong_token(refresh_token_factory):
    token = refresh_token_factory()
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    wrong_hash = hashlib.sha256(b"other-token").hexdigest()
    assert token_hash != wrong_hash
