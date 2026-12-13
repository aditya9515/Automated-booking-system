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


def get_booking(session,identifier,lock=False):
    statement=select(Booking).where(Booking.id==identifier).execution_options(populate_existing=True)
    if lock: statement=statement.with_for_update()
    return session.scalar(statement)

def lock_event(session,identifier):
    return session.scalar(select(Event).where(Event.id==identifier).with_for_update().execution_options(populate_existing=True))

def has_history(session,event_id):
    return session.scalar(select(Booking.id).where(Booking.event_id==event_id).limit(1)) is not None

def reserved_seats(session,event_id):
    return session.scalar(select(func.coalesce(func.sum(Booking.ticket_count),0)).where(Booking.event_id==event_id,Booking.status=="confirmed"))

def restore_seats(session,event_id,tickets):
    return session.scalar(update(Event).where(Event.id==event_id,Event.seats_available<=2147483647-tickets).values(seats_available=Event.seats_available+tickets).returning(Event.id))
