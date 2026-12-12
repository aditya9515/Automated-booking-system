from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)


class EventCreationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_code: str = Field(strict=True)
    name: str = Field(strict=True)
    venue: str = Field(strict=True)
    category: str = Field(strict=True)
    starts_at: AwareDatetime
    ticket_price: Decimal = Field(
        ge=Decimal("0"), le=Decimal("9999999999.99"),
        max_digits=12, decimal_places=2, allow_inf_nan=False,
    )
    seats_available: int = Field(strict=True, ge=0, le=2147483647)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_text(cls, value: str, info: ValidationInfo) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Must not be blank.")
        return trimmed if info.field_name == "event_code" else value

    @field_validator("starts_at", mode="before")
    @classmethod
    def validate_timestamp(cls, value: Any) -> datetime:
        if not isinstance(value, str):
            raise ValueError("Use an ISO 8601 timestamp with an explicit timezone offset.")
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            raise ValueError("Use an ISO 8601 timestamp with an explicit timezone offset.") from None


class EventResponse(BaseModel):
    id: int
    event_code: str
    name: str
    venue: str
    category: str
    starts_at: AwareDatetime
    ticket_price: Decimal
    seats_available: int

    @field_serializer("ticket_price")
    def serialize_price(self, value: Decimal) -> str:
        return format(value, ".2f")


class EventSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    venue: str | None = None
    category: str | None = None
    date_from: AwareDatetime | None = None
    date_to: AwareDatetime | None = None
    min_price: Decimal | None = Field(
        default=None, ge=Decimal("0"), le=Decimal("9999999999.99"),
        max_digits=12, decimal_places=2, allow_inf_nan=False,
    )
    max_price: Decimal | None = Field(
        default=None, ge=Decimal("0"), le=Decimal("9999999999.99"),
        max_digits=12, decimal_places=2, allow_inf_nan=False,
    )

    @field_validator("date_from", "date_to", mode="before")
    @classmethod
    def validate_timestamp(cls, value: Any) -> datetime | None:
        return None if value is None else EventCreationRequest.validate_timestamp(value)

    @model_validator(mode="after")
    def validate_ranges(self):
        if self.date_from is not None and self.date_to is not None and self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to.")
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError("min_price must not exceed max_price.")
        return self


class EventUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_code: str = Field(strict=True)
    name: str = Field(strict=True)
    venue: str = Field(strict=True)
    category: str = Field(strict=True)
    starts_at: AwareDatetime
    ticket_price: Decimal = Field(
        ge=Decimal("0"), le=Decimal("9999999999.99"),
        max_digits=12, decimal_places=2, allow_inf_nan=False,
    )

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_text(cls, value: str, info: ValidationInfo) -> str:
        return EventCreationRequest.validate_text(value, info)

    @field_validator("starts_at", mode="before")
    @classmethod
    def validate_timestamp(cls, value: Any) -> datetime:
        return EventCreationRequest.validate_timestamp(value)


class SeatAdditionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seats: int = Field(strict=True, gt=0, le=2147483647)
