"""Event consumer using Dapr pub/sub subscriptions."""
import logging
from dapr.ext.fastapi import DaprApp
from src.events.schemas import (
    TaskCreatedEvent,
    TaskUpdatedEvent,
    TaskCompletedEvent,
    TaskDeletedEvent,
    TaskReminderDueEvent
)

logger = logging.getLogger(__name__)


def register_event_handlers(dapr_app: DaprApp):
    """
    Register all event handlers with Dapr.

    Args:
        dapr_app: DaprApp instance to register handlers with
    """

    @dapr_app.subscribe(pubsub_name="kafka-pubsub", topic="task.created")
    async def on_task_created(event_data: dict):
        """
        Handle task created events.

        This can be extended to:
        - Send notifications to users
        - Update analytics/metrics
        - Trigger webhooks
        - Log to audit trail
        - Sync with external systems
        """
        try:
            event = TaskCreatedEvent(**event_data)
            logger.info(
                f"Task created: ID={event.task_id}, "
                f"Title='{event.title}', User={event.user_id}, "
                f"Priority={event.priority}"
            )

            # Future: Send notification
            # await notification_service.send_task_created(event)

            # Future: Update user analytics
            # await analytics_service.track_task_created(event)

        except Exception as e:
            logger.error(f"Error processing task.created event: {e}", exc_info=True)

    @dapr_app.subscribe(pubsub_name="kafka-pubsub", topic="task.updated")
    async def on_task_updated(event_data: dict):
        """Handle task updated events."""
        try:
            event = TaskUpdatedEvent(**event_data)
            logger.info(
                f"Task updated: ID={event.task_id}, "
                f"Changes: {event.new_values.keys()}"
            )

            # Future: Send update notification
            # await notification_service.send_task_updated(event)

        except Exception as e:
            logger.error(f"Error processing task.updated event: {e}", exc_info=True)

    @dapr_app.subscribe(pubsub_name="kafka-pubsub", topic="task.completed")
    async def on_task_completed(event_data: dict):
        """
        Handle task completed events.

        This can trigger:
        - Congratulations notifications
        - User statistics updates
        - Achievement unlocks
        - Next recurring task creation
        """
        try:
            event = TaskCompletedEvent(**event_data)
            logger.info(
                f"Task completed: ID={event.task_id}, "
                f"User={event.user_id}, "
                f"Time={event.completed_at}"
            )

            # Future: Send congratulations notification
            # await notification_service.send_task_completed(event)

            # Future: Update completion statistics
            # await analytics_service.track_task_completed(event)

        except Exception as e:
            logger.error(f"Error processing task.completed event: {e}", exc_info=True)

    @dapr_app.subscribe(pubsub_name="kafka-pubsub", topic="task.deleted")
    async def on_task_deleted(event_data: dict):
        """Handle task deleted events."""
        try:
            event = TaskDeletedEvent(**event_data)
            logger.info(
                f"Task deleted: ID={event.task_id}, "
                f"Title='{event.title}', User={event.user_id}"
            )

            # Future: Archive task data
            # await archive_service.archive_task(event)

        except Exception as e:
            logger.error(f"Error processing task.deleted event: {e}", exc_info=True)

    @dapr_app.subscribe(pubsub_name="kafka-pubsub", topic="task.reminder")
    async def on_task_reminder_due(event_data: dict):
        """
        Handle task reminder due events.

        This triggers reminder notifications to users.
        """
        try:
            event = TaskReminderDueEvent(**event_data)
            logger.info(
                f"Task reminder due: ID={event.task_id}, "
                f"Title='{event.title}', User={event.user_id}"
            )

            # Future: Send reminder notification
            # await notification_service.send_task_reminder(event)

        except Exception as e:
            logger.error(f"Error processing task.reminder event: {e}", exc_info=True)

    logger.info("Event handlers registered successfully")
