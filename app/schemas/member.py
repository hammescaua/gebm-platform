from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.member import SchoolGrade


class RoleSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str


class MemberCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    grade: SchoolGrade
    class_group: str | None = Field(default=None, max_length=10)
    role_id: UUID

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Full name must have at least 2 non-space characters.")
        return cleaned

    @field_validator("class_group")
    @classmethod
    def clean_class_group(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        return cleaned or None


class MemberUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    grade: SchoolGrade | None = None
    class_group: str | None = Field(default=None, max_length=10)
    role_id: UUID | None = None
    is_active: bool | None = None

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("full_name cannot be null.")
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Full name must have at least 2 non-space characters.")
        return cleaned

    @field_validator("grade", "role_id", "is_active")
    @classmethod
    def reject_null_required_fields(cls, value: object) -> object:
        if value is None:
            raise ValueError("This field cannot be null.")
        return value

    @field_validator("class_group")
    @classmethod
    def clean_class_group(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        return cleaned or None


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    grade: SchoolGrade
    class_group: str | None
    role_id: UUID
    role: RoleSummary
    is_active: bool
    created_at: datetime
