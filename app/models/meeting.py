from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, Text
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.member import Member


class MeetingStatus(StrEnum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Meeting(SQLModel, table=True):
    __tablename__ = "meetings"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    title: str = Field(max_length=150, index=True)
    scheduled_at: datetime = Field(index=True)
    location: str | None = Field(default=None, max_length=150)
    agenda: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    minutes: str | None = Field(default=None, sa_column=Column(Text, nullable=True))
    status: MeetingStatus = Field(default=MeetingStatus.SCHEDULED, index=True)
    created_by_id: UUID | None = Field(
        default=None,
        foreign_key="members.id",
        ondelete="SET NULL",
        index=True,
    )
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    created_by: Optional["Member"] = Relationship()  # noqa: UP045
