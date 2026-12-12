from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, sessionmaker

from app.dependencies import get_current_user, get_session_factory, require_admin
from app.schemas.events import EventCreationRequest, EventResponse
from app.services.events import DuplicateEventCodeError, EventCreationError, create_event
from app.services.events import EventReadError, get_upcoming_events


router = APIRouter(prefix="/api/events")


@router.post("", status_code=201, response_model=EventResponse)
def create(
    payload: EventCreationRequest,
    identity: Annotated[dict, Depends(require_admin)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> dict:
    try:
        return create_event(session_factory, **payload.model_dump())
    except DuplicateEventCodeError:
        raise HTTPException(
            status_code=409, detail="An event with this code already exists."
        ) from None
    except EventCreationError:
        raise HTTPException(status_code=500, detail="Unable to create event.") from None


@router.get("", response_model=list[EventResponse])
def list_events(
    identity: Annotated[dict, Depends(get_current_user)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> list[dict]:
    try:
        return get_upcoming_events(session_factory)
    except EventReadError:
        raise HTTPException(status_code=500, detail="Unable to retrieve events.") from None
