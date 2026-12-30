from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        hide_input_in_errors=True,
    )
    DATABASE_URL: SecretStr
    SECRET_KEY: SecretStr = Field(min_length=32)
    ALGORITHM: Literal["HS256"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(30, gt=0)
    LOAN_DAYS: int = Field(14, ge=1, le=3650)
    CORS_ORIGINS: list[str] = ["http://localhost:5500", "http://127.0.0.1:5500"]
    DEBUG: bool = False

    @field_validator("DATABASE_URL")
    @classmethod
    def validar_url(cls, value):
        try:
            url = make_url(value.get_secret_value())
            if url.get_backend_name() not in {"mysql", "sqlite"} or not url.database:
                raise ValueError
        except (ValueError, ArgumentError):
            raise ValueError("Configurá DATABASE_URL para MySQL o SQLite") from None
        return value


settings = Settings()
