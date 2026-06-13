import inspect

from app.core.config import Settings, get_settings


def test_settings_reads_telegram_bot_token(test_settings):
    assert test_settings.bot.token.startswith("0000000000:")


def test_settings_reads_jwt_secret(test_settings):
    assert test_settings.jwt.secret_key == "test-secret-key-at-least-32-chars-long"


def test_settings_reads_jwt_algorithm(test_settings):
    assert test_settings.jwt.algorithm == "HS256"


def test_settings_reads_redis_url(test_settings):
    assert test_settings.redis.url == "redis://fake/0"
    assert test_settings.redis_url == test_settings.redis.url


def test_settings_reads_rabbitmq_url(test_settings):
    assert "amqp://" in test_settings.rabbitmq.url
    assert test_settings.rabbitmq_url == test_settings.rabbitmq.url


def test_settings_reads_openrouter_api_key(test_settings):
    assert test_settings.openrouter.api_key == "test-openrouter-key"


def test_settings_reads_openrouter_base_url(test_settings):
    assert test_settings.openrouter.base_url == "https://openrouter.ai/api/v1"


def test_settings_reads_openrouter_model(test_settings):
    assert test_settings.openrouter.model == "openai/gpt-4o-mini"


def test_bot_service_has_no_database_url(test_settings):
    fields = Settings.model_fields
    assert "database" not in fields
    assert not hasattr(test_settings, "database")


def test_bot_service_has_no_postgresql_settings():
    settings = get_settings()
    assert not hasattr(settings, "database")


def test_bot_service_has_no_register_login_endpoints():
    import app.main as main_module

    source = inspect.getsource(main_module.create_app)
    assert "/auth/register" not in source
    assert "/auth/login" not in source
