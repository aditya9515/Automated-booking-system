from datetime import datetime
from decimal import Decimal

from sqlalchemy import delete, func, select, update, literal_column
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


def search_events(
    session: Session, *, name: str | None = None, venue: str | None = None,
    category: str | None = None, date_from: datetime | None = None,
    date_to: datetime | None = None, min_price: Decimal | None = None,
    max_price: Decimal | None = None,
) -> list[Event]:
    statement = select(Event).where(Event.starts_at > func.now())
    for column, value in ((Event.name, name), (Event.venue, venue), (Event.category, category)):
        if value is not None:
            escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = escaped if column is Event.category else f"%{escaped}%"
            statement = statement.where(column.ilike(pattern, escape="\\"))
    if date_from is not None:
        statement = statement.where(Event.starts_at >= date_from)
    if date_to is not None:
        statement = statement.where(Event.starts_at < date_to)
    if min_price is not None:
        statement = statement.where(Event.ticket_price >= min_price)
    if max_price is not None:
        statement = statement.where(Event.ticket_price <= max_price)
    return list(session.scalars(statement.order_by(Event.starts_at, Event.id)))


def update_event(
    session: Session, event_id: int, *, event_code: str, name: str, venue: str,
    category: str, starts_at: datetime, ticket_price: Decimal,
) -> Event | None:
    return session.execute(
        update(Event).where(Event.id == event_id).values(
            event_code=event_code, name=name, venue=venue, category=category,
            starts_at=starts_at, ticket_price=ticket_price,
        ).returning(Event, literal_column("old.starts_at"))
    ).first()


def delete_event(session: Session, event_id: int) -> int | None:
    return session.scalar(delete(Event).where(Event.id == event_id).returning(Event.id))


def get_event_by_id(session: Session, event_id: int) -> Event | None:
    return session.get(Event, event_id)


def add_seats(session: Session, event_id: int, *, seats: int) -> Event | None:
    return session.scalar(
        update(Event).where(
            Event.id == event_id,
            Event.seats_available <= 2147483647 - seats,
        ).values(seats_available=Event.seats_available + seats).returning(Event)
    )
