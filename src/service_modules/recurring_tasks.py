"""Recurring task service with cron-based scheduling."""
from croniter import croniter
from datetime import datetime, timedelta
from typing import Optional
from sqlmodel import Session, select
from src.database.models import Task
import logging

logger = logging.getLogger(__name__)

# Predefined recurring patterns
RECURRING_PATTERNS = {
    "daily": "0 9 * * *",  # 9 AM every day
    "weekly": "0 9 * * 1",  # 9 AM every Monday
    "monthly": "0 9 1 * *",  # 9 AM first day of month
    "yearly": "0 9 1 1 *"  # 9 AM January 1st
}


def validate_cron_pattern(pattern: str) -> bool:
    """
    Validate a cron expression.

    Args:
        pattern: Cron expression to validate.

    Returns:
        True if valid, False otherwise.
    """
    try:
        croniter(pattern)
        return True
    except (ValueError, KeyError):
        return False


def create_recurring_task(
    title: str,
    description: str,
    user_id: str,
    recurring_pattern: str,
    session: Session,
    priority: str = "medium",
    tags: str = ""
) -> Task:
    """
    Create a parent recurring task template.

    Args:
        title: Task title.
        description: Task description.
        user_id: User ID.
        recurring_pattern: Cron expression or predefined pattern name.
        session: Database session.
        priority: Task priority.
        tags: Task tags.

    Returns:
        The created parent task.

    Raises:
        ValueError: If the recurring pattern is invalid.
    """
    # Convert predefined pattern name to cron expression
    cron_expr = RECURRING_PATTERNS.get(recurring_pattern, recurring_pattern)

    # Validate cron expression
    if not validate_cron_pattern(cron_expr):
        raise ValueError(f"Invalid recurring pattern: {recurring_pattern}")

    # Create parent task (this acts as a template)
    task = Task(
        title=title,
        description=description,
        user_id=user_id,
        priority=priority,
        tags=tags,
        recurring_pattern=cron_expr,
        completed=False
    )
    session.add(task)
    session.commit()
    session.refresh(task)

    logger.info(f"Created recurring task template: {task.id} with pattern {cron_expr}")

    # Schedule first instance
    schedule_next_instance(task, session)

    return task


def schedule_next_instance(parent_task: Task, session: Session) -> Optional[Task]:
    """
    Create the next instance of a recurring task.

    Args:
        parent_task: The parent recurring task template.
        session: Database session.

    Returns:
        The created task instance, or None if scheduling failed.
    """
    if not parent_task.recurring_pattern:
        logger.warning(f"Task {parent_task.id} has no recurring pattern")
        return None

    try:
        # Calculate next occurrence from now
        cron = croniter(parent_task.recurring_pattern, datetime.utcnow())
        next_date = cron.get_next(datetime)

        # Create instance task
        instance = Task(
            title=parent_task.title,
            description=parent_task.description,
            user_id=parent_task.user_id,
            priority=parent_task.priority,
            tags=parent_task.tags,
            due_date=next_date,
            parent_task_id=parent_task.id,
            completed=False
        )
        session.add(instance)
        session.commit()
        session.refresh(instance)

        logger.info(
            f"Scheduled next instance of recurring task {parent_task.id}: "
            f"instance_id={instance.id}, due_date={next_date}"
        )

        return instance

    except Exception as e:
        logger.error(f"Failed to schedule next instance for task {parent_task.id}: {e}")
        return None


def get_recurring_task_instances(
    parent_task_id: int,
    user_id: str,
    session: Session
) -> list[Task]:
    """
    Get all instances of a recurring task.

    Args:
        parent_task_id: The parent task ID.
        user_id: User ID for security check.
        session: Database session.

    Returns:
        List of task instances.
    """
    statement = select(Task).where(
        Task.parent_task_id == parent_task_id,
        Task.user_id == user_id
    ).order_by(Task.due_date.desc())

    return list(session.exec(statement).all())


def check_and_schedule_recurring_tasks(session: Session) -> int:
    """
    Check all recurring tasks and schedule next instances if needed.
    This should be called periodically (e.g., daily via cron job).

    Args:
        session: Database session.

    Returns:
        Number of instances scheduled.
    """
    # Find all parent recurring tasks
    statement = select(Task).where(
        Task.recurring_pattern.is_not(None),
        Task.parent_task_id.is_(None)
    )

    parent_tasks = session.exec(statement).all()
    scheduled_count = 0

    for parent_task in parent_tasks:
        # Check if there's already a pending instance
        pending_statement = select(Task).where(
            Task.parent_task_id == parent_task.id,
            Task.completed == False,
            Task.due_date > datetime.utcnow()
        )
        pending_instance = session.exec(pending_statement).first()

        if not pending_instance:
            # No pending instance, schedule next one
            instance = schedule_next_instance(parent_task, session)
            if instance:
                scheduled_count += 1

    logger.info(f"Scheduled {scheduled_count} recurring task instances")
    return scheduled_count


def update_recurring_task_template(
    parent_task_id: int,
    user_id: str,
    session: Session,
    title: Optional[str] = None,
    description: Optional[str] = None,
    priority: Optional[str] = None,
    tags: Optional[str] = None,
    recurring_pattern: Optional[str] = None
) -> Optional[Task]:
    """
    Update a recurring task template. This affects future instances.

    Args:
        parent_task_id: The parent task ID.
        user_id: User ID for security check.
        session: Database session.
        title: New title (optional).
        description: New description (optional).
        priority: New priority (optional).
        tags: New tags (optional).
        recurring_pattern: New pattern (optional).

    Returns:
        Updated parent task or None if not found.
    """
    statement = select(Task).where(
        Task.id == parent_task_id,
        Task.user_id == user_id,
        Task.parent_task_id.is_(None)
    )
    parent_task = session.exec(statement).first()

    if not parent_task:
        return None

    if title is not None:
        parent_task.title = title
    if description is not None:
        parent_task.description = description
    if priority is not None:
        parent_task.priority = priority
    if tags is not None:
        parent_task.tags = tags
    if recurring_pattern is not None:
        cron_expr = RECURRING_PATTERNS.get(recurring_pattern, recurring_pattern)
        if not validate_cron_pattern(cron_expr):
            raise ValueError(f"Invalid recurring pattern: {recurring_pattern}")
        parent_task.recurring_pattern = cron_expr

    parent_task.updated_at = datetime.utcnow()
    session.add(parent_task)
    session.commit()
    session.refresh(parent_task)

    return parent_task
