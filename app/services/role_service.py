from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlmodel import Session, select

from app.models.member import Member
from app.models.role import Role
from app.schemas.role import RoleCreate, RoleUpdate


def list_roles(session: Session, include_inactive: bool = False) -> list[Role]:
    statement = select(Role)
    if not include_inactive:
        statement = statement.where(Role.is_active == True)  # noqa: E712
    statement = statement.order_by(Role.name)
    return list(session.exec(statement).all())


def get_role_by_id(session: Session, role_id: UUID) -> Role:
    role = session.get(Role, role_id)
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found.",
        )
    return role


def create_role(session: Session, data: RoleCreate) -> Role:
    existing = session.exec(
        select(Role).where(func.lower(Role.name) == data.name.lower())
    ).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A role named '{data.name}' already exists.",
        )

    role = Role(name=data.name, description=data.description)
    session.add(role)
    session.commit()
    session.refresh(role)
    return role


def update_role(session: Session, role_id: UUID, data: RoleUpdate) -> Role:
    role = get_role_by_id(session, role_id)
    updates = data.model_dump(exclude_unset=True)

    if "name" in updates and updates["name"] is not None:
        duplicate = session.exec(
            select(Role).where(
                func.lower(Role.name) == updates["name"].lower(),
                Role.id != role_id,
            )
        ).first()
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A role named '{updates['name']}' already exists.",
            )

    for field, value in updates.items():
        setattr(role, field, value)

    session.add(role)
    session.commit()
    session.refresh(role)
    return role


def deactivate_role(session: Session, role_id: UUID) -> None:
    role = get_role_by_id(session, role_id)

    active_member = session.exec(
        select(Member).where(
            Member.role_id == role_id,
            Member.is_active == True,  # noqa: E712
        )
    ).first()
    if active_member is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Cannot deactivate this role while active members are assigned to it. "
                "Reassign or deactivate those members first."
            ),
        )

    role.is_active = False
    session.add(role)
    session.commit()
