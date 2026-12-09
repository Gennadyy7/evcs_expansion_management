from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        extra='ignore',
        env_file='.env',
        env_file_encoding='utf-8',
    )

    db_url_env: str | None = Field(default=None, validation_alias='DB_URL')

    APP_ROOT_PATH: str = ''

    APP_HOST: str
    APP_PORT: int
    APP_RELOAD: bool

    DOCS_ENABLED: bool

    LOG_LEVEL: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

    DB_HOST: str | None = None
    DB_PORT: int | None = None
    DB_NAME: str | None = None
    DB_USER: str | None = None
    DB_PASSWORD: str | None = None

    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 3600
    DB_ECHO: bool = False

    API_PAGINATION_DEFAULT_LIMIT: int = Field(ge=1)
    API_PAGINATION_MAX_LIMIT: int = Field(ge=1)

    @model_validator(mode='after')
    def validate_db_config(self) -> Self:
        if self.db_url_env:
            return self

        missing = [
            name
            for name, value in {
                'DB_HOST': self.DB_HOST,
                'DB_PORT': self.DB_PORT,
                'DB_NAME': self.DB_NAME,
                'DB_USER': self.DB_USER,
                'DB_PASSWORD': self.DB_PASSWORD,
            }.items()
            if not value
        ]

        if missing:
            raise ValueError(
                f'Database configuration incomplete. DB_URL is not set. '
                f'Required environment variables: {", ".join(missing)}'
            )
        return self

    @model_validator(mode='after')
    def validate_pagination_limits(self) -> Self:
        if self.API_PAGINATION_DEFAULT_LIMIT > self.API_PAGINATION_MAX_LIMIT:
            raise ValueError(
                'API_PAGINATION_DEFAULT_LIMIT '
                f'({self.API_PAGINATION_DEFAULT_LIMIT}) must not exceed '
                f'API_PAGINATION_MAX_LIMIT ({self.API_PAGINATION_MAX_LIMIT})'
            )
        return self

    @property
    def DB_URL(self) -> str:  # noqa: N802
        if self.db_url_env:
            return self.db_url_env

        return (
            f'postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}'
            f'@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}'
        )


settings = Settings()  # type: ignore[call-arg]
