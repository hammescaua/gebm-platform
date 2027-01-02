from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import selectinload
from sqlmodel import Session, col, select

from app.models.event import Event, EventKind, EventStatus
from app.models.member import Member
from app.schemas.event import EventCreate, EventUpdate


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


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
            detail="Cannot assign an inactive member as event organizer.",
        )
    return member


def _validate_date_range(
    starts_at: datetime | None, ends_at: datetime | None
) -> None:
    if ends_at is not None and starts_at is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ends_at cannot be set without starts_at.",
        )
    if (
        starts_at is not None
        and ends_at is not None
        and _to_utc(ends_at) < _to_utc(starts_at)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ends_at must be greater than or equal to starts_at.",
        )


def list_events(
    session: Session,
    kind: EventKind | None = None,
    event_status: EventStatus | None = None,
    organizer_id: UUID | None = None,
    from_date: datetime | None = None,
    to_date: datetime | None = None,
    upcoming_only: bool = False,
    search: str | None = None,
    include_cancelled: bool = False,
) -> list[Event]:
    statement = select(Event).options(selectinload(Event.organizer))

    if kind is not None:
        statement = statement.where(Event.kind == kind)
    if event_status is not None:
        statement = statement.where(Event.status == event_status)
    elif not include_cancelled:
        statement = statement.where(Event.status != EventStatus.CANCELLED)

    if organizer_id is not None:
        statement = statement.where(Event.organizer_id == organizer_id)
    if upcoming_only:
        now = datetime.now(UTC)
        statement = statement.where(
            col(Event.starts_at) >= now,
            Event.status == EventStatus.PUBLISHED,
        )
    if from_date is not None:
        statement = statement.where(col(Event.starts_at) >= from_date)
    if to_date is not None:
        statement = statement.where(col(Event.starts_at) <= to_date)
    if search is not None and search.strip():
        statement = statement.where(
            col(Event.title).ilike(f"%{search.strip()}%")
        )

    statement = statement.order_by(
        col(Event.starts_at).asc().nulls_last(),
        col(Event.created_at).desc(),
    )
    return list(session.exec(statement).all())


def get_event_by_id(session: Session, event_id: UUID) -> Event:
    statement = (
        select(Event)
        .options(selectinload(Event.organizer))
        .where(Event.id == event_id)
    )
    event = session.exec(statement).first()
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )
    return event


def create_event(session: Session, data: EventCreate) -> Event:
    if data.organizer_id is not None:
        _get_active_member(session, data.organizer_id)

    now = datetime.now(UTC)
    event = Event(
        title=data.title,
        kind=data.kind,
        description=data.description,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
        location=data.location,
        status=data.status,
        organizer_id=data.organizer_id,
        published_at=now if data.status == EventStatus.PUBLISHED else None,
        created_at=now,
        updated_at=now,
    )
    session.add(event)
    session.commit()
    return get_event_by_id(session, event.id)


def update_event(session: Session, event_id: UUID, data: EventUpdate) -> Event:
    event = get_event_by_id(session, event_id)
    updates = data.model_dump(exclude_unset=True)

    if "organizer_id" in updates and updates["organizer_id"] is not None:
        _get_active_member(session, updates["organizer_id"])

    new_starts_at = updates.get("starts_at", event.starts_at)
    new_ends_at = updates.get("ends_at", event.ends_at)
    _validate_date_range(new_starts_at, new_ends_at)

    previous_status = event.status
    for field, value in updates.items():
        setattr(event, field, value)

    if updates:
        now = datetime.now(UTC)
        event.updated_at = now
        if (
            event.status == EventStatus.PUBLISHED
            and previous_status != EventStatus.PUBLISHED
        ):
            event.published_at = now
        elif (
            event.status == EventStatus.DRAFT
            and previous_status == EventStatus.PUBLISHED
        ):
            event.published_at = None

    session.add(event)
    session.commit()
    return get_event_by_id(session, event.id)


def cancel_event(session: Session, event_id: UUID) -> None:
    event = get_event_by_id(session, event_id)
    event.status = EventStatus.CANCELLED
    event.updated_at = datetime.now(UTC)
    session.add(event)
    session.commit()
