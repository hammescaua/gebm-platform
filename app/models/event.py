from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, Text
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.member import Member


class EventKind(StrEnum):
    EVENT = "event"
    ANNOUNCEMENT = "announcement"


class EventStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELLED = "cancelled"


class Event(SQLModel, table=True):
    __tablename__ = "events"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    title: str = Field(max_length=150, index=True)
    kind: EventKind = Field(default=EventKind.EVENT, index=True)
    description: str | None = Field(
        default=None, sa_column=Column(Text, nullable=True)
    )
    starts_at: datetime | None = Field(default=None, index=True)
    ends_at: datetime | None = Field(default=None)
    location: str | None = Field(default=None, max_length=150)
    status: EventStatus = Field(default=EventStatus.DRAFT, index=True)
    organizer_id: UUID | None = Field(
        default=None,
        foreign_key="members.id",
        ondelete="SET NULL",
        index=True,
    )
    published_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    organizer: Optional["Member"] = Relationship()  # noqa: UP045
