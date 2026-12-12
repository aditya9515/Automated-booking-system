from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import validate_password_input


class _CredentialsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    email: EmailStr
    password: str = Field(strict=True, repr=False)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) else value


class RegistrationRequest(_CredentialsRequest):
    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_input(value)


class LoginRequest(_CredentialsRequest):
    pass


class RegistrationResponse(BaseModel):
    id: int
    email: EmailStr
    role: Literal["customer"]


class LoginResponse(BaseModel):
    access_token: str = Field(repr=False)
    token_type: Literal["bearer"]
