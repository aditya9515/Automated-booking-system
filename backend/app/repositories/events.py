from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Event


def create_event(
    session: Session, *, event_code: str, name: str, venue: str, category: str,
    starts_at: datetime, ticket_price: Decimal, seats_available: int,
) -> Event:
    event = Event(
        event_code=event_code, name=name, venue=venue, category=category,
        starts_at=starts_at, ticket_price=ticket_price, seats_available=seats_available,
    )
    session.add(event)
    session.flush()
    return event


def get_upcoming_events(session: Session) -> list[Event]:
    return list(session.scalars(
        select(Event).where(Event.starts_at > func.now()).order_by(Event.starts_at, Event.id)
    ))
