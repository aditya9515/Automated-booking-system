import os
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    PostgresDsn,
    SecretStr,
    UrlConstraints,
    ValidationError,
    field_validator,
)


class Settings(BaseModel):
    database_url: Annotated[
        PostgresDsn, UrlConstraints(allowed_schemes=["postgresql+psycopg"])
    ]


class AuthSettings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    jwt_signing_secret: SecretStr

    @field_validator("jwt_signing_secret")
    @classmethod
    def validate_signing_secret(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if not secret.strip() or len(secret.encode("utf-8")) < 32:
            raise ValueError("JWT_SIGNING_SECRET must contain at least 32 bytes.")
        return value


def load_settings() -> Settings:
    try:
        return Settings.model_validate({"database_url": os.environ.get("DATABASE_URL")})
    except ValidationError:
        raise ValueError(
            "DATABASE_URL must be a valid postgresql+psycopg URL."
        ) from None


def load_auth_settings() -> AuthSettings:
    try:
        return AuthSettings.model_validate(
            {"jwt_signing_secret": os.environ.get("JWT_SIGNING_SECRET")}
        )
    except ValidationError:
        raise ValueError(
            "JWT_SIGNING_SECRET must be nonblank and contain at least 32 UTF-8 bytes."
        ) from None
