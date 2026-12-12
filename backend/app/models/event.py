from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Identity,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("event_code", name="uq_events_event_code"),
        CheckConstraint(
            "ticket_price >= 0 AND ticket_price <= 9999999999.99",
            name="ck_events_ticket_price",
        ),
        CheckConstraint("seats_available >= 0", name="ck_events_seats_available"),
        Index("ix_events_starts_at", "starts_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    event_code: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    venue: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    seats_available: Mapped[int] = mapped_column(Integer)
