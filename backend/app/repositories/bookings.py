from sqlalchemy import select, update, func
from app.models import Booking, Event

def deduct_seats(session, event_id, tickets):
    return session.scalar(update(Event).where(Event.id==event_id, Event.seats_available>=tickets).values(seats_available=Event.seats_available-tickets).returning(Event))

def database_now(session):
    return session.scalar(select(func.clock_timestamp()))

def create_booking(session, **values):
    booking=Booking(**values)
    session.add(booking)
    session.flush()
    return booking
