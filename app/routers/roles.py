from uuid import UUID

from fastapi import APIRouter, status

from app.core.database import SessionDep
from app.schemas.role import RoleCreate, RoleRead, RoleUpdate
from app.services import role_service

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("/", response_model=list[RoleRead])
def list_roles(session: SessionDep, include_inactive: bool = False) -> list[RoleRead]:
    return role_service.list_roles(session, include_inactive=include_inactive)


@router.get("/{role_id}", response_model=RoleRead)
def get_role(role_id: UUID, session: SessionDep) -> RoleRead:
    return role_service.get_role_by_id(session, role_id)


@router.post("/", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
def create_role(data: RoleCreate, session: SessionDep) -> RoleRead:
    return role_service.create_role(session, data)


@router.patch("/{role_id}", response_model=RoleRead)
def update_role(role_id: UUID, data: RoleUpdate, session: SessionDep) -> RoleRead:
    return role_service.update_role(session, role_id, data)


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(role_id: UUID, session: SessionDep) -> None:
    role_service.deactivate_role(session, role_id)
