"""Advanced task query service with search, filter, and sort capabilities."""
from typing import List, Optional
from sqlmodel import Session, select, or_
from src.database.models import Task


def search_tasks(
    user_id: str,
    session: Session,
    query: Optional[str] = None,
    priority: Optional[str] = None,
    tags: Optional[str] = None,
    completed: Optional[bool] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> List[Task]:
    """
    Advanced search for tasks with filters and sorting.

    Args:
        user_id: The user ID to filter tasks by.
        session: Database session.
        query: Text search query (searches title and description).
        priority: Filter by priority level.
        tags: Filter by tags (contains search).
        completed: Filter by completion status.
        sort_by: Column to sort by (created_at, updated_at, due_date, priority, title).
        sort_order: Sort order (asc or desc).

    Returns:
        List of tasks matching the search criteria.
    """
    statement = select(Task).where(Task.user_id == user_id)

    # Text search in title and description
    if query:
        statement = statement.where(
            or_(
                Task.title.ilike(f"%{query}%"),
                Task.description.ilike(f"%{query}%")
            )
        )

    # Filter by priority
    if priority:
        statement = statement.where(Task.priority == priority)

    # Filter by tags (contains search)
    if tags:
        statement = statement.where(Task.tags.ilike(f"%{tags}%"))

    # Filter by completion status
    if completed is not None:
        statement = statement.where(Task.completed == completed)

    # Sorting
    valid_sort_columns = ["created_at", "updated_at", "due_date", "priority", "title"]
    if sort_by not in valid_sort_columns:
        sort_by = "created_at"

    sort_column = getattr(Task, sort_by, Task.created_at)

    if sort_order == "desc":
        statement = statement.order_by(sort_column.desc())
    else:
        statement = statement.order_by(sort_column.asc())

    return list(session.exec(statement).all())


def get_tasks_by_priority(
    user_id: str,
    session: Session,
    priority: str
) -> List[Task]:
    """
    Get all tasks with a specific priority.

    Args:
        user_id: The user ID.
        session: Database session.
        priority: Priority level to filter by.

    Returns:
        List of tasks with the specified priority.
    """
    statement = select(Task).where(
        Task.user_id == user_id,
        Task.priority == priority,
        Task.completed == False
    ).order_by(Task.due_date.asc().nulls_last())

    return list(session.exec(statement).all())


def get_tasks_by_tag(
    user_id: str,
    session: Session,
    tag: str
) -> List[Task]:
    """
    Get all tasks containing a specific tag.

    Args:
        user_id: The user ID.
        session: Database session.
        tag: Tag to search for.

    Returns:
        List of tasks containing the specified tag.
    """
    statement = select(Task).where(
        Task.user_id == user_id,
        Task.tags.ilike(f"%{tag}%")
    ).order_by(Task.created_at.desc())

    return list(session.exec(statement).all())


def get_overdue_tasks(
    user_id: str,
    session: Session
) -> List[Task]:
    """
    Get all overdue tasks (due_date < now and not completed).

    Args:
        user_id: The user ID.
        session: Database session.

    Returns:
        List of overdue tasks.
    """
    from datetime import datetime

    statement = select(Task).where(
        Task.user_id == user_id,
        Task.due_date < datetime.utcnow(),
        Task.completed == False
    ).order_by(Task.due_date.asc())

    return list(session.exec(statement).all())


def get_upcoming_tasks(
    user_id: str,
    session: Session,
    days: int = 7
) -> List[Task]:
    """
    Get tasks due within the next N days.

    Args:
        user_id: The user ID.
        session: Database session.
        days: Number of days to look ahead.

    Returns:
        List of tasks due within the specified period.
    """
    from datetime import datetime, timedelta

    now = datetime.utcnow()
    future = now + timedelta(days=days)

    statement = select(Task).where(
        Task.user_id == user_id,
        Task.due_date >= now,
        Task.due_date <= future,
        Task.completed == False
    ).order_by(Task.due_date.asc())

    return list(session.exec(statement).all())
