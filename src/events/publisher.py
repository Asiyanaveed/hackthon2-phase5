"""Event publisher using Dapr pub/sub."""
import logging
from typing import Optional
from dapr.clients import DaprClient
from src.events.schemas import BaseEvent

logger = logging.getLogger(__name__)


class EventPublisher:
    """Publishes events to Dapr pub/sub component."""

    def __init__(self, pubsub_name: str = "kafka-pubsub"):
        """
        Initialize event publisher.

        Args:
            pubsub_name: Name of the Dapr pub/sub component
        """
        self.pubsub_name = pubsub_name

    async def publish(self, topic: str, event: BaseEvent) -> bool:
        """
        Publish an event to the specified topic.

        Args:
            topic: Topic name to publish to
            event: Event object to publish

        Returns:
            True if published successfully, False otherwise
        """
        try:
            async with DaprClient() as client:
                await client.publish_event(
                    pubsub_name=self.pubsub_name,
                    topic_name=topic,
                    data=event.model_dump_json(),
                    data_content_type="application/json"
                )
                logger.info(
                    f"Published event {event.event_type} to topic {topic} "
                    f"(event_id: {event.event_id})"
                )
                return True
        except Exception as e:
            logger.error(
                f"Failed to publish event {event.event_type} to {topic}: {e}",
                exc_info=True
            )
            # Don't fail the main request if event publishing fails
            return False

    async def publish_batch(self, topic: str, events: list[BaseEvent]) -> int:
        """
        Publish multiple events to the same topic.

        Args:
            topic: Topic name to publish to
            events: List of event objects to publish

        Returns:
            Number of successfully published events
        """
        success_count = 0
        for event in events:
            if await self.publish(topic, event):
                success_count += 1
        return success_count
