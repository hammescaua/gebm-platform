from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.database import SessionDep
from app.models.meeting import MeetingStatus
from app.schemas.meeting import MeetingCreate, MeetingRead, MeetingUpdate
from app.services import meeting_service

router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.get("/", response_model=list[MeetingRead])
def list_meetings(
    session: SessionDep,
    meeting_status: Annotated[MeetingStatus | None, Query(alias="status")] = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    search: str | None = None,
    include_cancelled: bool = False,
) -> list[MeetingRead]:
    return meeting_service.list_meetings(
        session,
        meeting_status=meeting_status,
        from_date=from_date,
        to_date=to_date,
        search=search,
        include_cancelled=include_cancelled,
    )


@router.get("/{meeting_id}", response_model=MeetingRead)
def get_meeting(meeting_id: UUID, session: SessionDep) -> MeetingRead:
    return meeting_service.get_meeting_by_id(session, meeting_id)


@router.post("/", response_model=MeetingRead, status_code=status.HTTP_201_CREATED)
def create_meeting(data: MeetingCreate, session: SessionDep) -> MeetingRead:
    return meeting_service.create_meeting(session, data)


@router.patch("/{meeting_id}", response_model=MeetingRead)
def update_meeting(
    meeting_id: UUID, data: MeetingUpdate, session: SessionDep
) -> MeetingRead:
    return meeting_service.update_meeting(session, meeting_id, data)


@router.delete("/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_meeting(meeting_id: UUID, session: SessionDep) -> None:
    meeting_service.cancel_meeting(session, meeting_id)
