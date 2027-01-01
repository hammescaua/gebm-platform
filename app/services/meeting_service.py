from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import selectinload
from sqlmodel import Session, col, select

from app.models.meeting import Meeting, MeetingStatus
from app.models.member import Member
from app.schemas.meeting import MeetingCreate, MeetingUpdate


def _get_active_member(session: Session, member_id: UUID) -> Member:
    member = session.get(Member, member_id)
    if member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found.",
        )
    if not member.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign an inactive member as meeting creator.",
        )
    return member


def list_meetings(
    session: Session,
    meeting_status: MeetingStatus | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    search: str | None = None,
    include_cancelled: bool = False,
) -> list[Meeting]:
    statement = select(Meeting).options(selectinload(Meeting.created_by))

    if meeting_status is not None:
        statement = statement.where(Meeting.status == meeting_status)
    elif not include_cancelled:
        statement = statement.where(Meeting.status != MeetingStatus.CANCELLED)

    if from_date is not None:
        statement = statement.where(Meeting.scheduled_at >= from_date)
    if to_date is not None:
        statement = statement.where(Meeting.scheduled_at <= to_date)
    if search is not None and search.strip():
        statement = statement.where(
            col(Meeting.title).ilike(f"%{search.strip()}%")
        )

    statement = statement.order_by(col(Meeting.scheduled_at).desc())
    return list(session.exec(statement).all())


def get_meeting_by_id(session: Session, meeting_id: UUID) -> Meeting:
    statement = (
        select(Meeting)
        .options(selectinload(Meeting.created_by))
        .where(Meeting.id == meeting_id)
    )
    meeting = session.exec(statement).first()
    if meeting is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found.",
        )
    return meeting


def create_meeting(session: Session, data: MeetingCreate) -> Meeting:
    if data.created_by_id is not None:
        _get_active_member(session, data.created_by_id)

    meeting = Meeting(
        title=data.title,
        scheduled_at=data.scheduled_at,
        location=data.location,
        agenda=data.agenda,
        minutes=data.minutes,
        status=data.status,
        created_by_id=data.created_by_id,
    )
    session.add(meeting)
    session.commit()
    return get_meeting_by_id(session, meeting.id)


def update_meeting(
    session: Session, meeting_id: UUID, data: MeetingUpdate
) -> Meeting:
    meeting = get_meeting_by_id(session, meeting_id)
    updates = data.model_dump(exclude_unset=True)

    if "created_by_id" in updates and updates["created_by_id"] is not None:
        _get_active_member(session, updates["created_by_id"])

    for field, value in updates.items():
        setattr(meeting, field, value)

    if updates:
        meeting.updated_at = datetime.now(UTC)

    session.add(meeting)
    session.commit()
    return get_meeting_by_id(session, meeting.id)


def cancel_meeting(session: Session, meeting_id: UUID) -> None:
    meeting = get_meeting_by_id(session, meeting_id)
    if meeting.status == MeetingStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot cancel a meeting that is already completed.",
        )
    meeting.status = MeetingStatus.CANCELLED
    meeting.updated_at = datetime.now(UTC)
    session.add(meeting)
    session.commit()
