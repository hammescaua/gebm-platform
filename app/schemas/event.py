from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.event import EventKind, EventStatus
from app.schemas.meeting import MemberSummary


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


class EventCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    kind: EventKind = EventKind.EVENT
    description: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = Field(default=None, max_length=150)
    status: EventStatus = EventStatus.DRAFT
    organizer_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Event title must have at least 3 non-space characters.")
        return cleaned

    @field_validator("description", "location")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)

    @model_validator(mode="after")
    def validate_date_range(self) -> "EventCreate":
        if self.ends_at is not None and self.starts_at is None:
            raise ValueError("ends_at cannot be set without starts_at.")
        if (
            self.starts_at is not None
            and self.ends_at is not None
            and _to_utc(self.ends_at) < _to_utc(self.starts_at)
        ):
            raise ValueError("ends_at must be greater than or equal to starts_at.")
        return self


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    kind: EventKind | None = None
    description: str | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    location: str | None = Field(default=None, max_length=150)
    status: EventStatus | None = None
    organizer_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("title cannot be null.")
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Event title must have at least 3 non-space characters.")
        return cleaned

    @field_validator("kind", "status")
    @classmethod
    def reject_null_required_fields(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value

    @field_validator("description", "location")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    kind: EventKind
    description: str | None
    starts_at: datetime | None
    ends_at: datetime | None
    location: str | None
    status: EventStatus
    organizer_id: UUID | None
    organizer: MemberSummary | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
