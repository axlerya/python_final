import inspect

from app.core.config import DatabaseSettings, JwtSettings, Settings, get_settings


def test_settings_reads_database_config(test_settings):
    assert test_settings.database.host
    assert test_settings.database.port == 5432
    assert test_settings.database.user
    assert test_settings.database.password
    assert test_settings.database.db


def test_settings_reads_jwt_secret(test_settings):
    assert test_settings.jwt.secret_key == "test-secret-key-at-least-32-chars-long"


def test_settings_reads_jwt_algorithm(test_settings):
    assert test_settings.jwt.algorithm == "HS256"


def test_settings_reads_access_token_expire_minutes(test_settings):
    assert test_settings.jwt.access_token_expire_minutes == 60


def test_settings_reads_refresh_token_expire_days(test_settings):
    assert test_settings.jwt.refresh_token_expire_days == 14


def test_database_uri_uses_postgresql(test_settings):
    uri = test_settings.database.uri
    assert uri.startswith("postgresql+asyncpg://")
    assert "sqlite" not in uri.lower()


def test_settings_has_no_sqlite_config():
    fields = Settings.model_fields
    assert "sqlite" not in fields
    assert isinstance(get_settings().database, DatabaseSettings)
    assert isinstance(get_settings().jwt, JwtSettings)


def test_auth_service_has_no_telegram_bot_logic():
    import app.main as main_module

    source = inspect.getsource(main_module)
    assert "aiogram" not in source
    assert "telegram" not in source.lower()


def test_auth_service_has_no_openrouter_client():
    import app

    app_paths = [p for p in dir(app) if not p.startswith("_")]
    assert "OpenRouter" not in str(app_paths)
