from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import CreatedAtMixin
from app.db.models import RefreshToken, User


def test_user_table_name():
    assert User.__tablename__ == "users"


def test_user_id_is_uuid():
    col = User.__table__.c.id
    assert isinstance(col.type, UUID)


def test_user_id_has_uuidv7_server_default():
    default = User.__table__.c.id.server_default
    assert default is not None
    assert "uuidv7" in str(default.arg)


def test_user_email_is_unique():
    assert User.__table__.c.email.unique is True


def test_user_password_hash_not_nullable():
    assert User.__table__.c.password_hash.nullable is False


def test_user_role_default_is_user():
    default = User.__table__.c.role.server_default
    assert default is not None
    assert "user" in str(default.arg)


def test_user_created_at_has_server_default():
    assert issubclass(User, CreatedAtMixin)
    default = User.__table__.c.created_at.server_default
    assert default is not None


def test_refresh_token_table_name():
    assert RefreshToken.__tablename__ == "refresh_tokens"


def test_refresh_token_id_is_uuid():
    col = RefreshToken.__table__.c.id
    assert isinstance(col.type, UUID)


def test_refresh_token_user_id_is_foreign_key():
    col = RefreshToken.__table__.c.user_id
    assert isinstance(col.type, UUID)
    assert len(col.foreign_keys) == 1
    fk = next(iter(col.foreign_keys))
    assert fk.target_fullname == "users.id"


def test_refresh_token_hash_is_unique():
    assert RefreshToken.__table__.c.token_hash.unique is True


def test_refresh_token_expires_at_not_nullable():
    assert RefreshToken.__table__.c.expires_at.nullable is False
    assert isinstance(RefreshToken.__table__.c.expires_at.type, DateTime)


def test_refresh_token_revoked_at_nullable():
    assert RefreshToken.__table__.c.revoked_at.nullable is True


def test_refresh_token_has_no_replaced_by_token_id_column():
    """Documented gap: rotation tracking via replaced_by_token_id is not implemented."""
    assert "replaced_by_token_id" not in RefreshToken.__table__.c
