from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.database import SessionDep
from app.models.event import EventKind, EventStatus
from app.schemas.event import EventCreate, EventRead, EventUpdate
from app.services import event_service

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("/", response_model=list[EventRead])
def list_events(
    session: SessionDep,
    kind: EventKind | None = None,
    event_status: Annotated[EventStatus | None, Query(alias="status")] = None,
    organizer_id: UUID | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    upcoming_only: bool = False,
    search: str | None = None,
    include_cancelled: bool = False,
) -> list[EventRead]:
    return event_service.list_events(
        session,
        kind=kind,
        event_status=event_status,
        organizer_id=organizer_id,
        from_date=from_date,
        to_date=to_date,
        upcoming_only=upcoming_only,
        search=search,
        include_cancelled=include_cancelled,
    )


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: UUID, session: SessionDep) -> EventRead:
    return event_service.get_event_by_id(session, event_id)


@router.post("/", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(data: EventCreate, session: SessionDep) -> EventRead:
    return event_service.create_event(session, data)


@router.patch("/{event_id}", response_model=EventRead)
def update_event(
    event_id: UUID, data: EventUpdate, session: SessionDep
) -> EventRead:
    return event_service.update_event(session, event_id, data)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: UUID, session: SessionDep) -> None:
    event_service.cancel_event(session, event_id)
