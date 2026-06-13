from functools import lru_cache

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DevSettings(BaseModel):
    mode: bool = False


class DatabaseSettings(BaseModel):
    host: str = "localhost"
    port: int = 5432
    password: str
    user: str
    db: str
    echo: bool = False

    @property
    def uri(self) -> str:
        return (
            f"postgresql+asyncpg://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.db}"
        )


class JwtSettings(BaseModel):
    secret_key: str = Field(
        min_length=16,
        default="dev-only-change-me-please-use-32plus-chars",
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 14


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        env_nested_delimiter="__",
    )

    app_name: str = "Auth Service"
    env: str = "dev"
    cors_origins: str = ""

    database: DatabaseSettings
    jwt: JwtSettings = JwtSettings()
    dev: DevSettings = DevSettings()


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
