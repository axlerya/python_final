from functools import lru_cache

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DevSettings(BaseModel):
    mode: bool = False


class BotSettings(BaseModel):
    token: str = Field(min_length=1)


class AuthServiceSettings(BaseModel):
    url: str = "http://auth_service:8000"


class JwtSettings(BaseModel):
    secret_key: str = Field(
        min_length=16,
        default="dev-only-change-me-please-use-32plus-chars",
    )
    algorithm: str = "HS256"


class RabbitMqSettings(BaseModel):
    url: str = "amqp://guest:guest@rabbitmq:5672/"


class RedisSettings(BaseModel):
    url: str = "redis://redis:6379/0"


class OpenRouterSettings(BaseModel):
    api_key: str = ""
    base_url: str = "https://openrouter.ai/api/v1"
    model: str = "openai/gpt-4o-mini"
    timeout_seconds: float = 60.0
    max_tokens: int = 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        env_nested_delimiter="__",
    )

    app_name: str = "Bot Service"
    env: str = "dev"
    cors_origins: str = ""
    dev: DevSettings = DevSettings()

    bot: BotSettings
    auth_service: AuthServiceSettings = AuthServiceSettings()
    jwt: JwtSettings = JwtSettings()
    rabbitmq: RabbitMqSettings = RabbitMqSettings()
    redis: RedisSettings = RedisSettings()
    openrouter: OpenRouterSettings = OpenRouterSettings()

    @property
    def redis_url(self) -> str:
        return self.redis.url

    @property
    def rabbitmq_url(self) -> str:
        return self.rabbitmq.url


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
