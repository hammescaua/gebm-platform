from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.meeting import MeetingStatus


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class MemberSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str


class MeetingCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    scheduled_at: datetime
    location: str | None = Field(default=None, max_length=150)
    agenda: str | None = None
    minutes: str | None = None
    status: MeetingStatus = MeetingStatus.SCHEDULED
    created_by_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Meeting title must have at least 3 non-space characters.")
        return cleaned

    @field_validator("location", "agenda", "minutes")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class MeetingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    scheduled_at: datetime | None = None
    location: str | None = Field(default=None, max_length=150)
    agenda: str | None = None
    minutes: str | None = None
    status: MeetingStatus | None = None
    created_by_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("title cannot be null.")
        cleaned = " ".join(value.split())
        if len(cleaned) < 3:
            raise ValueError("Meeting title must have at least 3 non-space characters.")
        return cleaned

    @field_validator("scheduled_at", "status")
    @classmethod
    def reject_null_required_fields(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value

    @field_validator("location", "agenda", "minutes")
    @classmethod
    def clean_optional_fields(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class MeetingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    scheduled_at: datetime
    location: str | None
    agenda: str | None
    minutes: str | None
    status: MeetingStatus
    created_by_id: UUID | None
    created_by: MemberSummary | None
    created_at: datetime
    updated_at: datetime
