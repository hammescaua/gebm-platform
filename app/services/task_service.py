from datetime import UTC, date, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import selectinload
from sqlmodel import Session, col, select

from app.models.meeting import Meeting, MeetingStatus
from app.models.member import Member
from app.models.task import Task, TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate


def _get_active_member(session: Session, member_id: UUID) -> Member:
    member = session.get(Member, member_id)
    if member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found.",
        )
    if not member.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign a task to an inactive member.",
        )
    return member


def _get_valid_meeting(session: Session, meeting_id: UUID) -> Meeting:
    meeting = session.get(Meeting, meeting_id)
    if meeting is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meeting not found.",
        )
    if meeting.status == MeetingStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot link a task to a cancelled meeting.",
        )
    return meeting


def list_tasks(
    session: Session,
    task_status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: UUID | None = None,
    meeting_id: UUID | None = None,
    unassigned_only: bool = False,
    overdue_only: bool = False,
    due_before: date | None = None,
    search: str | None = None,
    include_cancelled: bool = False,
) -> list[Task]:
    statement = select(Task).options(
        selectinload(Task.assignee),
        selectinload(Task.meeting),
    )

    if task_status is not None:
        statement = statement.where(Task.status == task_status)
    elif not include_cancelled:
        statement = statement.where(Task.status != TaskStatus.CANCELLED)

    if priority is not None:
        statement = statement.where(Task.priority == priority)
    if unassigned_only:
        statement = statement.where(col(Task.assignee_id).is_(None))
    elif assignee_id is not None:
        statement = statement.where(Task.assignee_id == assignee_id)
    if meeting_id is not None:
        statement = statement.where(Task.meeting_id == meeting_id)
    if overdue_only:
        today = datetime.now(UTC).date()
        statement = statement.where(
            col(Task.due_date) < today,
            col(Task.status).in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]),
        )
    if due_before is not None:
        statement = statement.where(col(Task.due_date) <= due_before)
    if search is not None and search.strip():
        statement = statement.where(
            col(Task.title).ilike(f"%{search.strip()}%")
        )

    statement = statement.order_by(
        col(Task.due_date).asc().nulls_last(),
        col(Task.created_at).desc(),
    )
    return list(session.exec(statement).all())


def get_task_by_id(session: Session, task_id: UUID) -> Task:
    statement = (
        select(Task)
        .options(
            selectinload(Task.assignee),
            selectinload(Task.meeting),
        )
        .where(Task.id == task_id)
    )
    task = session.exec(statement).first()
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )
    return task


def create_task(session: Session, data: TaskCreate) -> Task:
    if data.assignee_id is not None:
        _get_active_member(session, data.assignee_id)
    if data.meeting_id is not None:
        _get_valid_meeting(session, data.meeting_id)

    now = datetime.now(UTC)
    task = Task(
        title=data.title,
        description=data.description,
        status=data.status,
        priority=data.priority,
        due_date=data.due_date,
        assignee_id=data.assignee_id,
        meeting_id=data.meeting_id,
        completed_at=now if data.status == TaskStatus.DONE else None,
        created_at=now,
        updated_at=now,
    )
    session.add(task)
    session.commit()
    return get_task_by_id(session, task.id)


def update_task(session: Session, task_id: UUID, data: TaskUpdate) -> Task:
    task = get_task_by_id(session, task_id)
    updates = data.model_dump(exclude_unset=True)

    if "assignee_id" in updates and updates["assignee_id"] is not None:
        _get_active_member(session, updates["assignee_id"])
    if "meeting_id" in updates and updates["meeting_id"] is not None:
        _get_valid_meeting(session, updates["meeting_id"])

    previous_status = task.status
    for field, value in updates.items():
        setattr(task, field, value)

    if updates:
        now = datetime.now(UTC)
        task.updated_at = now
        if task.status == TaskStatus.DONE and previous_status != TaskStatus.DONE:
            task.completed_at = now
        elif task.status != TaskStatus.DONE and previous_status == TaskStatus.DONE:
            task.completed_at = None

    session.add(task)
    session.commit()
    return get_task_by_id(session, task.id)


def cancel_task(session: Session, task_id: UUID) -> None:
    task = get_task_by_id(session, task_id)
    if task.status == TaskStatus.DONE:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot cancel a task that is already completed.",
        )
    task.status = TaskStatus.CANCELLED
    task.updated_at = datetime.now(UTC)
    session.add(task)
    session.commit()
