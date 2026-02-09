from typing import List, Optional
from sqlmodel import Session, select
from src.database.models import Task, User, Conversation, Message
from src.db import get_session, engine
from src.auth import hash_password, verify_password
from datetime import datetime
from uuid import uuid4
import asyncio
import logging

# Import event publishing
try:
    from src.events.publisher import EventPublisher
    from src.events.schemas import (
        TaskCreatedEvent,
        TaskUpdatedEvent,
        TaskCompletedEvent,
        TaskUncompletedEvent,
        TaskDeletedEvent
    )
    EVENTS_ENABLED = True
except ImportError:
    EVENTS_ENABLED = False
    logging.warning("Event publishing disabled: Dapr packages not installed")

logger = logging.getLogger(__name__)


# User Service Functions

def create_user(email: str, password: str, session: Session) -> User:
    """
    Create a new user with email and hashed password.

    Args:
        email: The user's email address.
        password: The user's plain text password.
        session: Database session.

    Returns:
        The newly created User object.
    """
    user = User(email=email, password_hash=hash_password(password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def get_user_by_email(email: str, session: Session) -> Optional[User]:
    """
    Retrieve a user by their email address.

    Args:
        email: The user's email address.
        session: Database session.

    Returns:
        The User object if found, otherwise None.
    """
    statement = select(User).where(User.email == email)
    user = session.exec(statement).first()
    return user


def get_user_by_id(user_id: int, session: Session) -> Optional[User]:
    """
    Retrieve a user by their ID.

    Args:
        user_id: The user's ID.
        session: Database session.

    Returns:
        The User object if found, otherwise None.
    """
    statement = select(User).where(User.id == user_id)
    user = session.exec(statement).first()
    return user


def authenticate_user(email: str, password: str, session: Session) -> Optional[User]:
    """
    Authenticate a user with email and password.

    Args:
        email: The user's email address.
        password: The user's plain text password.
        session: Database session.

    Returns:
        The User object if authentication succeeds, otherwise None.
    """
    user = get_user_by_email(email, session)
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_task(
    title: str,
    description: str,
    user_id: str,
    session: Session,
    priority: str = "medium",
    tags: str = "",
    due_date: Optional[datetime] = None,
    reminder_at: Optional[datetime] = None,
    recurring_pattern: Optional[str] = None
) -> Task:
    """
    Creates a new task and saves it to the database for a specific user.

    Args:
        title: The title of the task.
        description: The description of the task.
        user_id: The Better Auth user identifier.
        session: Database session.
        priority: Task priority (low, medium, high, urgent).
        tags: Comma-separated tags.
        due_date: Due date for the task.
        reminder_at: When to send a reminder.
        recurring_pattern: Cron pattern for recurring tasks.

    Returns:
        The newly created Task object.
    """
    task = Task(
        title=title,
        description=description,
        user_id=user_id,
        priority=priority,
        tags=tags,
        due_date=due_date,
        reminder_at=reminder_at,
        recurring_pattern=recurring_pattern
    )
    session.add(task)
    session.commit()
    session.refresh(task)

    # Publish task created event
    if EVENTS_ENABLED:
        try:
            publisher = EventPublisher()
            event = TaskCreatedEvent(
                event_id=str(uuid4()),
                event_type="task.created",
                user_id=user_id,
                timestamp=datetime.utcnow(),
                task_id=task.id,
                title=task.title,
                description=task.description,
                priority=task.priority,
                tags=task.tags,
                due_date=task.due_date,
                recurring_pattern=task.recurring_pattern
            )
            # Run async publish in sync context
            asyncio.create_task(publisher.publish("task.created", event))
        except Exception as e:
            logger.error(f"Failed to publish task.created event: {e}")

    return task


def get_task_by_id(task_id: int, user_id: str, session: Session) -> Optional[Task]:
    """
    Retrieves a single task by its ID for a specific user.

    Args:
        task_id: The ID of the task to retrieve.
        user_id: The Better Auth user identifier.
        session: Database session.

    Returns:
        The Task object if found, otherwise None.
    """
    statement = select(Task).where(Task.id == task_id, Task.user_id == user_id)
    task = session.exec(statement).first()
    return task


def get_all_tasks(user_id: str, session: Session) -> List[Task]:
    """
    Retrieves all tasks for a specific user.

    Args:
        user_id: The Better Auth user identifier.
        session: Database session.

    Returns:
        A list of all Task objects for the user.
    """
    statement = (
        select(Task)
        .where(Task.user_id == user_id)
        .order_by(Task.created_at.desc())
    )
    tasks = session.exec(statement).all()
    return list(tasks)


def update_task(
    task_id: int,
    user_id: str,
    session: Session,
    title: Optional[str] = None,
    description: Optional[str] = None,
    priority: Optional[str] = None,
    tags: Optional[str] = None,
    due_date: Optional[datetime] = None,
    reminder_at: Optional[datetime] = None
) -> Optional[Task]:
    """
    Updates an existing task for a specific user.

    Args:
        task_id: The ID of the task to update.
        user_id: The Better Auth user identifier.
        session: Database session.
        title: The new title for the task (optional).
        description: The new description for the task (optional).
        priority: The new priority (optional).
        tags: The new tags (optional).
        due_date: The new due date (optional).
        reminder_at: The new reminder time (optional).

    Returns:
        The updated Task object if found, otherwise None.
    """
    task = get_task_by_id(task_id, user_id, session)
    if not task:
        return None

    # Track old values for event
    old_values = {}
    new_values = {}

    if title is not None and task.title != title:
        old_values["title"] = task.title
        task.title = title
        new_values["title"] = title

    if description is not None and task.description != description:
        old_values["description"] = task.description
        task.description = description
        new_values["description"] = description

    if priority is not None and task.priority != priority:
        old_values["priority"] = task.priority
        task.priority = priority
        new_values["priority"] = priority

    if tags is not None and task.tags != tags:
        old_values["tags"] = task.tags
        task.tags = tags
        new_values["tags"] = tags

    if due_date is not None and task.due_date != due_date:
        old_values["due_date"] = str(task.due_date) if task.due_date else None
        task.due_date = due_date
        new_values["due_date"] = str(due_date)

    if reminder_at is not None and task.reminder_at != reminder_at:
        old_values["reminder_at"] = str(task.reminder_at) if task.reminder_at else None
        task.reminder_at = reminder_at
        new_values["reminder_at"] = str(reminder_at)

    task.updated_at = datetime.utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)

    # Publish task updated event if there were changes
    if EVENTS_ENABLED and new_values:
        try:
            publisher = EventPublisher()
            event = TaskUpdatedEvent(
                event_id=str(uuid4()),
                event_type="task.updated",
                user_id=user_id,
                timestamp=datetime.utcnow(),
                task_id=task.id,
                old_values=old_values,
                new_values=new_values
            )
            asyncio.create_task(publisher.publish("task.updated", event))
        except Exception as e:
            logger.error(f"Failed to publish task.updated event: {e}")

    return task


def delete_task(task_id: int, user_id: str, session: Session) -> bool:
    """
    Deletes a task by its ID for a specific user.

    Args:
        task_id: The ID of the task to delete.
        user_id: The Better Auth user identifier.
        session: Database session.

    Returns:
        True if the task was deleted, False otherwise.
    """
    task = get_task_by_id(task_id, user_id, session)
    if not task:
        return False

    # Store task info before deletion
    task_title = task.title

    session.delete(task)
    session.commit()

    # Publish task deleted event
    if EVENTS_ENABLED:
        try:
            publisher = EventPublisher()
            event = TaskDeletedEvent(
                event_id=str(uuid4()),
                event_type="task.deleted",
                user_id=user_id,
                timestamp=datetime.utcnow(),
                task_id=task_id,
                title=task_title
            )
            asyncio.create_task(publisher.publish("task.deleted", event))
        except Exception as e:
            logger.error(f"Failed to publish task.deleted event: {e}")

    return True


def toggle_task_completion(task_id: int, user_id: str, session: Session) -> Optional[Task]:
    """
    Toggles the 'completed' status of a task for a specific user.

    Args:
        task_id: The ID of the task to toggle.
        user_id: The Better Auth user identifier.
        session: Database session.

    Returns:
        The updated Task object if found, otherwise None.
    """
    task = get_task_by_id(task_id, user_id, session)
    if not task:
        return None

    was_completed = task.completed
    task.completed = not task.completed
    task.updated_at = datetime.utcnow()
    session.add(task)
    session.commit()
    session.refresh(task)

    # Publish completion event
    if EVENTS_ENABLED:
        try:
            publisher = EventPublisher()
            if task.completed:
                event = TaskCompletedEvent(
                    event_id=str(uuid4()),
                    event_type="task.completed",
                    user_id=user_id,
                    timestamp=datetime.utcnow(),
                    task_id=task.id,
                    completed_at=task.updated_at
                )
                asyncio.create_task(publisher.publish("task.completed", event))
            else:
                event = TaskUncompletedEvent(
                    event_id=str(uuid4()),
                    event_type="task.uncompleted",
                    user_id=user_id,
                    timestamp=datetime.utcnow(),
                    task_id=task.id
                )
                asyncio.create_task(publisher.publish("task.uncompleted", event))
        except Exception as e:
            logger.error(f"Failed to publish task completion event: {e}")

    return task


# Conversation and Message Service Functions

def create_conversation(user_id: str, title: str = "New Conversation", session: Optional[Session] = None) -> Conversation:
    """
    Create a new conversation for a user.

    Args:
        user_id: The Better Auth user identifier.
        title: Title of the conversation.
        session: Database session (optional, will create one if not provided).

    Returns:
        The newly created Conversation object.
    """
    if session is None:
        with Session(engine) as new_session:
            return create_conversation(user_id, title, new_session)

    conversation = Conversation(user_id=user_id, title=title)
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation


def get_conversation(conversation_id: int, user_id: str, session: Optional[Session] = None) -> Optional[Conversation]:
    """
    Get a conversation by ID for a user.

    Args:
        conversation_id: The conversation ID.
        user_id: The Better Auth user identifier.
        session: Database session (optional).

    Returns:
        The Conversation object if found, otherwise None.
    """
    if session is None:
        with Session(engine) as new_session:
            return get_conversation(conversation_id, user_id, new_session)

    statement = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id
    )
    conversation = session.exec(statement).first()
    return conversation


def get_user_conversations(user_id: str, session: Optional[Session] = None) -> List[Conversation]:
    """
    Get all conversations for a user.

    Args:
        user_id: The Better Auth user identifier.
        session: Database session (optional).

    Returns:
        A list of Conversation objects.
    """
    if session is None:
        with Session(engine) as new_session:
            return get_user_conversations(user_id, new_session)

    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
    )
    conversations = session.exec(statement).all()
    return list(conversations)


def add_message(conversation_id: int, role: str, content: str, session: Optional[Session] = None) -> Message:
    """
    Add a message to a conversation.

    Args:
        conversation_id: The conversation ID.
        role: Role of the message sender (user, assistant, system).
        content: Content of the message.
        session: Database session (optional).

    Returns:
        The newly created Message object.
    """
    if session is None:
        with Session(engine) as new_session:
            return add_message(conversation_id, role, content, new_session)

    message = Message(conversation_id=conversation_id, role=role, content=content)
    session.add(message)

    # Update conversation's updated_at timestamp
    conversation = session.get(Conversation, conversation_id)
    if conversation:
        conversation.updated_at = datetime.utcnow()
        session.add(conversation)

    session.commit()
    session.refresh(message)
    return message


def get_conversation_messages(conversation_id: int, user_id: str, session: Optional[Session] = None) -> List[Message]:
    """
    Get all messages in a conversation.

    Args:
        conversation_id: The conversation ID.
        user_id: The Better Auth user identifier.
        session: Database session (optional).

    Returns:
        A list of Message objects.
    """
    if session is None:
        with Session(engine) as new_session:
            return get_conversation_messages(conversation_id, user_id, new_session)

    # Verify user owns the conversation
    conversation = get_conversation(conversation_id, user_id, session)
    if not conversation:
        return []

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    messages = session.exec(statement).all()
    return list(messages)
