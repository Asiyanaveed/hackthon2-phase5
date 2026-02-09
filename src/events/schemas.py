"""Event schemas for the Todo application."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any


class BaseEvent(BaseModel):
    """Base event model with common fields."""
    event_id: str
    event_type: str
    user_id: str
    timestamp: datetime
    metadata: Dict[str, Any] = {}


class TaskCreatedEvent(BaseEvent):
    """Event emitted when a task is created."""
    task_id: int
    title: str
    description: Optional[str]
    priority: str
    tags: str
    due_date: Optional[datetime]
    recurring_pattern: Optional[str]


class TaskUpdatedEvent(BaseEvent):
    """Event emitted when a task is updated."""
    task_id: int
    old_values: Dict[str, Any]
    new_values: Dict[str, Any]


class TaskCompletedEvent(BaseEvent):
    """Event emitted when a task is marked as completed."""
    task_id: int
    completed_at: datetime


class TaskUncompletedEvent(BaseEvent):
    """Event emitted when a task is marked as incomplete."""
    task_id: int


class TaskDeletedEvent(BaseEvent):
    """Event emitted when a task is deleted."""
    task_id: int
    title: str


class TaskReminderDueEvent(BaseEvent):
    """Event emitted when a task reminder is due."""
    task_id: int
    title: str
    reminder_at: datetime
    due_date: Optional[datetime]
