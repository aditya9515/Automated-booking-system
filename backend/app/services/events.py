from app.repositories.bookings import has_history, reserved_seats
from datetime import datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.repositories.events import create_event as persist_event
from app.repositories.events import get_upcoming_events as find_upcoming_events
from app.repositories.events import search_events as find_events
from app.repositories.events import update_event as replace_event
from app.repositories.events import delete_event as remove_event
from app.repositories.events import add_seats as increase_seats, get_event_by_id


class EventCreationError(Exception):
    pass


class DuplicateEventCodeError(EventCreationError):
    pass


def create_event(
    session_factory: sessionmaker[Session], *, event_code: str, name: str,
    venue: str, category: str, starts_at: datetime, ticket_price: Decimal,
    seats_available: int,
) -> dict:
    try:
        with session_factory.begin() as session:
            event = persist_event(
                session, event_code=event_code, name=name, venue=venue,
                category=category, starts_at=starts_at, ticket_price=ticket_price,
                seats_available=seats_available,
            )
            result = {
                "id": event.id, "event_code": event.event_code, "name": event.name,
                "venue": event.venue, "category": event.category,
                "starts_at": event.starts_at, "ticket_price": event.ticket_price,
                "seats_available": event.seats_available,
            }
    except IntegrityError as error:
        if (
            error.orig.sqlstate == "23505"
            and error.orig.diag.constraint_name == "uq_events_event_code"
        ):
            raise DuplicateEventCodeError from None
        raise EventCreationError from None
    except SQLAlchemyError:
        raise EventCreationError from None
    return result


class EventReadError(Exception):
    pass


def _event_data(event) -> dict:
    return {field: getattr(event, field) for field in (
        "id", "event_code", "name", "venue", "category", "starts_at",
        "ticket_price", "seats_available",
    )}


def get_upcoming_events(session_factory: sessionmaker[Session]) -> list[dict]:
    try:
        with session_factory() as session:
            return [_event_data(event) for event in find_upcoming_events(session)]
    except SQLAlchemyError:
        raise EventReadError from None


def search_events(session_factory: sessionmaker[Session], **filters) -> list[dict]:
    try:
        with session_factory() as session:
            return [_event_data(event) for event in find_events(session, **filters)]
    except SQLAlchemyError:
        raise EventReadError from None


class EventNotFoundError(Exception):
    pass


class EventUpdateError(Exception):
    pass


def update_event(session_factory: sessionmaker[Session], event_id: int, **metadata) -> dict:
    try:
        with session_factory.begin() as session:
            row = replace_event(session, event_id, **metadata)
            if row is None:
                raise EventNotFoundError
            event, previous_start = row
            if previous_start != metadata["starts_at"] and has_history(session,event_id):
                raise EventHistoryConflict
            result = _event_data(event)
    except IntegrityError as error:
        if (
            error.orig.sqlstate == "23505"
            and error.orig.diag.constraint_name == "uq_events_event_code"
        ):
            raise DuplicateEventCodeError from None
        raise EventUpdateError from None
    except SQLAlchemyError:
        raise EventUpdateError from None
    return result


class EventDeletionError(Exception):
    pass


def delete_event(session_factory: sessionmaker[Session], event_id: int) -> None:
    try:
        with session_factory.begin() as session:
            if remove_event(session, event_id) is None:
                raise EventNotFoundError
    except IntegrityError as error:
        if error.orig.sqlstate in {"23503", "23001"} and error.orig.diag.constraint_name == "bookings_event_id_fkey":
            raise EventHistoryConflict from None
        raise EventDeletionError from None
    except SQLAlchemyError:
        raise EventDeletionError from None


class SeatAdditionError(Exception):
    pass


class SeatCapacityError(Exception):
    pass


def add_seats(session_factory: sessionmaker[Session], event_id: int, *, seats: int) -> dict:
    try:
        with session_factory.begin() as session:
            event = increase_seats(session, event_id, seats=seats)
            if event is None:
                if get_event_by_id(session, event_id) is None:
                    raise EventNotFoundError
                raise SeatCapacityError
            if event.seats_available + reserved_seats(session,event_id) > 2147483647:
                raise SeatCapacityError
            result = _event_data(event)
    except SQLAlchemyError:
        raise SeatAdditionError from None
    return result


class EventHistoryConflict(Exception):
    pass
