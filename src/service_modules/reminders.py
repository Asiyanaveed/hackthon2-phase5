"""Reminder service for checking and triggering task reminders."""
from datetime import datetime
from sqlmodel import Session, select
from src.database.models import Task
from uuid import uuid4
import logging

logger = logging.getLogger(__name__)

# Import event publishing
try:
    from src.events.publisher import EventPublisher
    from src.events.schemas import TaskReminderDueEvent
    EVENTS_ENABLED = True
except ImportError:
    EVENTS_ENABLED = False
    logger.warning("Event publishing disabled: Dapr packages not installed")


async def check_due_reminders(session: Session) -> int:
    """
    Check for tasks with due reminders and publish reminder events.
    This should be called periodically (e.g., every minute via Dapr cron binding).

    Args:
        session: Database session.

    Returns:
        Number of reminders triggered.
    """
    now = datetime.utcnow()

    # Find tasks with reminder_at <= now and not completed
    statement = select(Task).where(
        Task.reminder_at <= now,
        Task.reminder_at.is_not(None),
        Task.completed == False
    )

    tasks = session.exec(statement).all()
    reminder_count = 0

    if not EVENTS_ENABLED:
        logger.warning("Events disabled, skipping reminder publishing")
        return 0

    publisher = EventPublisher()

    for task in tasks:
        try:
            # Publish reminder event
            event = TaskReminderDueEvent(
                event_id=str(uuid4()),
                event_type="task.reminder.due",
                user_id=task.user_id,
                timestamp=now,
                task_id=task.id,
                title=task.title,
                reminder_at=task.reminder_at,
                due_date=task.due_date
            )

            await publisher.publish("task.reminder", event)

            # Clear reminder_at so we don't notify again
            task.reminder_at = None
            session.add(task)
            reminder_count += 1

            logger.info(f"Reminder triggered for task {task.id}: '{task.title}'")

        except Exception as e:
            logger.error(f"Failed to trigger reminder for task {task.id}: {e}")

    session.commit()

    if reminder_count > 0:
        logger.info(f"Triggered {reminder_count} reminders")

    return reminder_count


def get_upcoming_reminders(
    user_id: str,
    session: Session,
    hours: int = 24
) -> list[Task]:
    """
    Get tasks with reminders due in the next N hours.

    Args:
        user_id: User ID.
        session: Database session.
        hours: Number of hours to look ahead.

    Returns:
        List of tasks with upcoming reminders.
    """
    from datetime import timedelta

    now = datetime.utcnow()
    future = now + timedelta(hours=hours)

    statement = select(Task).where(
        Task.user_id == user_id,
        Task.reminder_at >= now,
        Task.reminder_at <= future,
        Task.completed == False
    ).order_by(Task.reminder_at.asc())

    return list(session.exec(statement).all())


def set_task_reminder(
    task_id: int,
    user_id: str,
    reminder_at: datetime,
    session: Session
) -> bool:
    """
    Set or update a reminder for a task.

    Args:
        task_id: Task ID.
        user_id: User ID for security check.
        reminder_at: When to trigger the reminder.
        session: Database session.

    Returns:
        True if successful, False otherwise.
    """
    statement = select(Task).where(
        Task.id == task_id,
        Task.user_id == user_id
    )
    task = session.exec(statement).first()

    if not task:
        logger.warning(f"Task {task_id} not found for user {user_id}")
        return False

    task.reminder_at = reminder_at
    task.updated_at = datetime.utcnow()
    session.add(task)
    session.commit()

    logger.info(f"Set reminder for task {task_id} at {reminder_at}")
    return True


def cancel_task_reminder(
    task_id: int,
    user_id: str,
    session: Session
) -> bool:
    """
    Cancel a task reminder.

    Args:
        task_id: Task ID.
        user_id: User ID for security check.
        session: Database session.

    Returns:
        True if successful, False otherwise.
    """
    statement = select(Task).where(
        Task.id == task_id,
        Task.user_id == user_id
    )
    task = session.exec(statement).first()

    if not task:
        return False

    task.reminder_at = None
    task.updated_at = datetime.utcnow()
    session.add(task)
    session.commit()

    logger.info(f"Cancelled reminder for task {task_id}")
    return True
