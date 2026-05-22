import logging
from aiokafka import AIOKafkaProducer

from models import NotificationData
from config import NOTIFICATIONS_KAFKA_TOPIC

logger = logging.getLogger(__name__)


class NotificationManager:
    def __init__(self,
    producer: AIOKafkaProducer
    ) -> None:
        self.producer = producer

    async def send(
        self,
        telegram_id: int,
        text_content: str
    ) -> None:
        data = NotificationData(
            telegram_id=telegram_id,
            text_content=text_content
        )

        await self.producer.send_and_wait(
            NOTIFICATIONS_KAFKA_TOPIC,
            data.model_dump_json().encode("utf-8")
        )

        logger.debug(f"Sent {text_content} to {telegram_id}")
