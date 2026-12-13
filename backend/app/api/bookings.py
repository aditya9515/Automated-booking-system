from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path
from app.dependencies import get_current_user,get_session_factory
from app.schemas.bookings import BookingRequest,BookingResponse
from app.services.bookings import book_tickets,BookingConflict,BookingNotFound,BookingForbidden,BookingError
router=APIRouter(prefix="/api")

@router.post("/events/{event_id}/book",status_code=201,response_model=BookingResponse)
def book(event_id:Annotated[int,Path(gt=0,le=9223372036854775807)],payload:BookingRequest,identity:Annotated[dict,Depends(get_current_user)],factory:Annotated[object,Depends(get_session_factory)]):
    try:
        return book_tickets(factory,identity["id"],event_id,tickets=payload.tickets)
    except BookingNotFound:
        raise HTTPException(404,"Event not found.") from None
    except BookingConflict:
        raise HTTPException(409,"Event has started or insufficient seats are available.") from None
    except BookingError:
        raise HTTPException(500,"Unable to book tickets.") from None


from app.schemas.bookings import BookingHistoryResponse
from app.services.bookings import my_bookings
@router.get("/bookings/me",response_model=list[BookingHistoryResponse])
def mine(identity:Annotated[dict,Depends(get_current_user)],factory:Annotated[object,Depends(get_session_factory)]):
    try: return my_bookings(factory,identity["id"])
    except BookingError: raise HTTPException(500,"Unable to retrieve bookings.") from None


from app.services.bookings import cancel_booking
@router.post("/bookings/{booking_id}/cancel",response_model=BookingResponse)
def cancel(booking_id:Annotated[int,Path(gt=0,le=9223372036854775807)],identity:Annotated[dict,Depends(get_current_user)],factory:Annotated[object,Depends(get_session_factory)]):
    try: return cancel_booking(factory,identity["id"],booking_id)
    except BookingNotFound: raise HTTPException(404,"Booking not found.") from None
    except BookingForbidden: raise HTTPException(403,"Booking belongs to another user.") from None
    except BookingConflict: raise HTTPException(409,"Booking cannot be cancelled.") from None
    except BookingError: raise HTTPException(500,"Unable to cancel booking.") from None
