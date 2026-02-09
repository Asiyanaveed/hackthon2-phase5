"""Service layer modules for Phase V."""
# Re-export all functions from the main services module for backward compatibility
import sys
import os

# Add parent directory to path to import services.py
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from services import (
    # User services
    create_user,
    get_user_by_email,
    get_user_by_id,
    authenticate_user,
    # Task services
    create_task,
    get_task_by_id,
    get_all_tasks,
    update_task,
    delete_task,
    toggle_task_completion,
    # Conversation services
    create_conversation,
    get_conversation,
    get_user_conversations,
    add_message,
    get_conversation_messages,
)

__all__ = [
    # User services
    'create_user',
    'get_user_by_email',
    'get_user_by_id',
    'authenticate_user',
    # Task services
    'create_task',
    'get_task_by_id',
    'get_all_tasks',
    'update_task',
    'delete_task',
    'toggle_task_completion',
    # Conversation services
    'create_conversation',
    'get_conversation',
    'get_user_conversations',
    'add_message',
    'get_conversation_messages',
]
