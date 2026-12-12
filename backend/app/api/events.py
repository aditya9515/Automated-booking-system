from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy.orm import Session, sessionmaker

from app.dependencies import get_current_user, get_session_factory, require_admin
from app.schemas.events import EventCreationRequest, EventResponse, EventSearchRequest
from app.services.events import DuplicateEventCodeError, EventCreationError, create_event
from app.services.events import EventReadError, get_upcoming_events
from app.services.events import search_events
from app.schemas.events import EventUpdateRequest
from app.services.events import EventNotFoundError, EventUpdateError, update_event
from app.services.events import EventDeletionError, delete_event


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


@router.get("/search", response_model=list[EventResponse])
def search(
    filters: Annotated[EventSearchRequest, Query()],
    identity: Annotated[dict, Depends(get_current_user)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> list[dict]:
    try:
        return search_events(session_factory, **filters.model_dump())
    except EventReadError:
        raise HTTPException(status_code=500, detail="Unable to retrieve events.") from None


@router.put("/{event_id}", response_model=EventResponse)
def update(
    event_id: Annotated[int, Path(gt=0, le=9223372036854775807)],
    payload: EventUpdateRequest,
    identity: Annotated[dict, Depends(require_admin)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> dict:
    try:
        return update_event(session_factory, event_id, **payload.model_dump())
    except EventNotFoundError:
        raise HTTPException(status_code=404, detail="Event not found.") from None
    except DuplicateEventCodeError:
        raise HTTPException(
            status_code=409, detail="An event with this code already exists."
        ) from None
    except EventUpdateError:
        raise HTTPException(status_code=500, detail="Unable to update event.") from None


@router.delete("/{event_id}", status_code=204)
def delete(
    event_id: Annotated[int, Path(gt=0, le=9223372036854775807)],
    identity: Annotated[dict, Depends(require_admin)],
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> Response:
    try:
        delete_event(session_factory, event_id)
    except EventNotFoundError:
        raise HTTPException(status_code=404, detail="Event not found.") from None
    except EventDeletionError:
        raise HTTPException(status_code=500, detail="Unable to delete event.") from None
    return Response(status_code=204)
