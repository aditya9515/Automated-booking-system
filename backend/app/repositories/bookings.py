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


def list_bookings(session,user_id):
    return session.execute(select(Booking,Event).join(Event,Booking.event_id==Event.id).where(Booking.user_id==user_id).order_by(Booking.booked_at.desc(),Booking.id.desc())).all()
