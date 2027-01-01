from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from app.core.database import SessionDep
from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services import task_service

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/", response_model=list[TaskRead])
def list_tasks(
    session: SessionDep,
    task_status: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: TaskPriority | None = None,
    assignee_id: UUID | None = None,
    meeting_id: UUID | None = None,
    unassigned_only: bool = False,
    overdue_only: bool = False,
    due_before: date | None = None,
    search: str | None = None,
    include_cancelled: bool = False,
) -> list[TaskRead]:
    return task_service.list_tasks(
        session,
        task_status=task_status,
        priority=priority,
        assignee_id=assignee_id,
        meeting_id=meeting_id,
        unassigned_only=unassigned_only,
        overdue_only=overdue_only,
        due_before=due_before,
        search=search,
        include_cancelled=include_cancelled,
    )


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: UUID, session: SessionDep) -> TaskRead:
    return task_service.get_task_by_id(session, task_id)


@router.post("/", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, session: SessionDep) -> TaskRead:
    return task_service.create_task(session, data)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(
    task_id: UUID, data: TaskUpdate, session: SessionDep
) -> TaskRead:
    return task_service.update_task(session, task_id, data)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: UUID, session: SessionDep) -> None:
    task_service.cancel_task(session, task_id)
