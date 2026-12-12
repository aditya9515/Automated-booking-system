import os
from typing import Annotated

from pydantic import BaseModel, PostgresDsn, UrlConstraints, ValidationError


class Settings(BaseModel):
    database_url: Annotated[
        PostgresDsn, UrlConstraints(allowed_schemes=["postgresql+psycopg"])
    ]


def load_settings() -> Settings:
    try:
        return Settings.model_validate({"database_url": os.environ.get("DATABASE_URL")})
    except ValidationError:
        raise ValueError(
            "DATABASE_URL must be a valid postgresql+psycopg URL."
        ) from None
