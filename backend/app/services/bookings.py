from sqlalchemy.exc import SQLAlchemyError
from app.repositories import bookings as repository

class BookingConflict(Exception): pass
class BookingNotFound(Exception): pass
class BookingForbidden(Exception): pass
class BookingError(Exception): pass

def booking_data(booking):
    return {field:getattr(booking,field) for field in ("id","event_id","ticket_count","total_price","booked_at","status")}

def book_tickets(factory,user_id,event_id,*,tickets):
    try:
        with factory.begin() as session:
            event=repository.deduct_seats(session,event_id,tickets)
            if event is None:
                from app.repositories.events import get_event_by_id
                if get_event_by_id(session,event_id) is None: raise BookingNotFound
                raise BookingConflict
            if event.starts_at<=repository.database_now(session): raise BookingConflict
            booking=repository.create_booking(session,user_id=user_id,event_id=event_id,ticket_count=tickets,total_price=event.ticket_price*tickets,status="confirmed")
            result=booking_data(booking)
        return result
    except SQLAlchemyError:
        raise BookingError from None


def my_bookings(factory,user_id):
    from app.services.events import _event_data
    try:
        with factory() as session:
            return [booking_data(booking)|{"event":_event_data(event)} for booking,event in repository.list_bookings(session,user_id)]
    except SQLAlchemyError:
        raise BookingError from None


def cancel_booking(factory,user_id,booking_id):
    try:
        with factory.begin() as session:
            booking=repository.get_booking(session,booking_id)
            if booking is None: raise BookingNotFound
            if booking.user_id!=user_id: raise BookingForbidden
            event=repository.lock_event(session,booking.event_id)
            booking=repository.get_booking(session,booking_id,lock=True)
            if booking.user_id!=user_id: raise BookingForbidden
            if booking.status!="confirmed" or event.starts_at<=repository.database_now(session): raise BookingConflict
            if repository.restore_seats(session,event.id,booking.ticket_count) is None: raise BookingConflict
            booking.status="cancelled"
            session.flush()
            result=booking_data(booking)
        return result
    except SQLAlchemyError:
        raise BookingError from None
