from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import selectinload
from sqlmodel import Session, col, select

from app.models.member import Member, SchoolGrade
from app.models.role import Role
from app.schemas.member import MemberCreate, MemberUpdate


def _get_active_role(session: Session, role_id: UUID) -> Role:
    role = session.get(Role, role_id)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )
    if not role.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign an inactive role to a member.",
        )
    return role


def list_members(
    session: Session,
    include_inactive: bool = False,
    grade: SchoolGrade | None = None,
    role_id: UUID | None = None,
    search: str | None = None,
) -> list[Member]:
    statement = select(Member).options(selectinload(Member.role))

    if not include_inactive:
        statement = statement.where(Member.is_active == True)  # noqa: E712
    if grade is not None:
        statement = statement.where(Member.grade == grade)
    if role_id is not None:
        statement = statement.where(Member.role_id == role_id)
    if search is not None and search.strip():
        statement = statement.where(
            col(Member.full_name).ilike(f"%{search.strip()}%")
        )

    statement = statement.order_by(Member.full_name)
    return list(session.exec(statement).all())


def get_member_by_id(session: Session, member_id: UUID) -> Member:
    statement = (
        select(Member)
        .options(selectinload(Member.role))
        .where(Member.id == member_id)
    )
    member = session.exec(statement).first()
    if member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found.",
        )
    return member


def create_member(session: Session, data: MemberCreate) -> Member:
    _get_active_role(session, data.role_id)

    member = Member(
        full_name=data.full_name,
        grade=data.grade,
        class_group=data.class_group,
        role_id=data.role_id,
    )
    session.add(member)
    session.commit()
    return get_member_by_id(session, member.id)


def update_member(
    session: Session, member_id: UUID, data: MemberUpdate
) -> Member:
    member = get_member_by_id(session, member_id)
    updates = data.model_dump(exclude_unset=True)

    if "role_id" in updates:
        _get_active_role(session, updates["role_id"])
    elif updates.get("is_active") is True:
        _get_active_role(session, member.role_id)

    for field, value in updates.items():
        setattr(member, field, value)

    session.add(member)
    session.commit()
    return get_member_by_id(session, member.id)


def deactivate_member(session: Session, member_id: UUID) -> None:
    member = get_member_by_id(session, member_id)
    member.is_active = False
    session.add(member)
    session.commit()
