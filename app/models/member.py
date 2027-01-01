from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.role import Role


class SchoolGrade(StrEnum):
    EF_6 = "6_ef"
    EF_7 = "7_ef"
    EF_8 = "8_ef"
    EF_9 = "9_ef"
    EM_1 = "1_em"
    EM_2 = "2_em"
    EM_3 = "3_em"


class Member(SQLModel, table=True):
    __tablename__ = "members"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    full_name: str = Field(max_length=150, index=True)
    grade: SchoolGrade
    class_group: str | None = Field(default=None, max_length=10)
    role_id: UUID = Field(foreign_key="roles.id", ondelete="RESTRICT", index=True)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    role: "Role" = Relationship(back_populates="members")
