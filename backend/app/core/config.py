import warnings
from typing import Self

from pydantic import EmailStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_SECRET_KEY = "dev-local-secret-change-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_ignore_empty=True,
        extra="ignore",
    )

    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Full Stack App"
    SECRET_KEY: str = _DEFAULT_SECRET_KEY
    # 60 minutes * 24 hours * 8 days = 8 days
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 8
    FRONTEND_HOST: str = "http://localhost:5173"
    CORS_ORIGINS: str = ""
    FASTAPI_ENV: str | None = None

    DATABASE_URL: str = "sqlite:///./app.db"

    @property
    def all_cors_origins(self) -> list[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]
        frontend = self.FRONTEND_HOST.strip().rstrip("/")
        if frontend and frontend not in origins:
            origins.insert(0, frontend)
        return origins

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        database_url = str(value).strip()
        for scheme in ("postgres://", "postgresql://"):
            if database_url.startswith(scheme):
                return database_url.replace(scheme, "postgresql+psycopg://", 1)
        return database_url

    FIRST_SUPERUSER: EmailStr = "admin@example.com"
    FIRST_SUPERUSER_PASSWORD: str = "changethis123"
    FIRST_DEMO_USER: EmailStr = "user@example.com"
    FIRST_DEMO_USER_PASSWORD: str = "userpass123"

    @model_validator(mode="after")
    def _warn_on_default_secret(self) -> Self:
        if self.FASTAPI_ENV == "production" and self.SECRET_KEY == _DEFAULT_SECRET_KEY:
            warnings.warn(
                "SECRET_KEY is using the default development value; "
                "set a strong SECRET_KEY in production.",
                stacklevel=1,
            )
        return self


settings = Settings()
