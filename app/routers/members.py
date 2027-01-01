from uuid import UUID

from fastapi import APIRouter, status

from app.core.database import SessionDep
from app.models.member import SchoolGrade
from app.schemas.member import MemberCreate, MemberRead, MemberUpdate
from app.services import member_service

router = APIRouter(prefix="/members", tags=["Members"])


@router.get("/", response_model=list[MemberRead])
def list_members(
    session: SessionDep,
    include_inactive: bool = False,
    grade: SchoolGrade | None = None,
    role_id: UUID | None = None,
    search: str | None = None,
) -> list[MemberRead]:
    return member_service.list_members(
        session,
        include_inactive=include_inactive,
        grade=grade,
        role_id=role_id,
        search=search,
    )


@router.get("/{member_id}", response_model=MemberRead)
def get_member(member_id: UUID, session: SessionDep) -> MemberRead:
    return member_service.get_member_by_id(session, member_id)


@router.post("/", response_model=MemberRead, status_code=status.HTTP_201_CREATED)
def create_member(data: MemberCreate, session: SessionDep) -> MemberRead:
    return member_service.create_member(session, data)


@router.patch("/{member_id}", response_model=MemberRead)
def update_member(
    member_id: UUID, data: MemberUpdate, session: SessionDep
) -> MemberRead:
    return member_service.update_member(session, member_id, data)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(member_id: UUID, session: SessionDep) -> None:
    member_service.deactivate_member(session, member_id)
