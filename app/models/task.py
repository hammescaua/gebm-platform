from datetime import UTC, date, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, Text
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.meeting import Meeting
    from app.models.member import Member


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    title: str = Field(max_length=150, index=True)
    description: str | None = Field(
        default=None, sa_column=Column(Text, nullable=True)
    )
    status: TaskStatus = Field(default=TaskStatus.TODO, index=True)
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, index=True)
    due_date: date | None = Field(default=None, index=True)
    assignee_id: UUID | None = Field(
        default=None,
        foreign_key="members.id",
        ondelete="SET NULL",
        index=True,
    )
    meeting_id: UUID | None = Field(
        default=None,
        foreign_key="meetings.id",
        ondelete="SET NULL",
        index=True,
    )
    completed_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    assignee: Optional["Member"] = Relationship()  # noqa: UP045
    meeting: Optional["Meeting"] = Relationship()  # noqa: UP045
