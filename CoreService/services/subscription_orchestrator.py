from services.subscription_helper import SubscriptionHelper
from services.notification_manager import NotificationManager
from typing import Any


class SubscriptionOrchestrator:
    def __init__(
        self,
        subscription_helper: SubscriptionHelper,
        notification_manager: NotificationManager
    ) -> None:
        self.subscription_helper = subscription_helper
        self.notification_manager = notification_manager

    async def handle_subscribe(
        self,
        telegram_id: int,
        service_id: int,
        params: dict[str, Any]
    ) -> None:
        message = await self.subscription_helper.subscribe(
            telegram_id,
            service_id,
            params
        )
        
        await self.notification_manager.send(telegram_id, message)

    async def handle_unsubscribe(
        self,
        telegram_id: int,
        service_id: int,
        params: dict[str, Any]
    ) -> None:
        message = await self.subscription_helper.unsubscribe(
            telegram_id,
            service_id,
            params
        )
        
        await self.notification_manager.send(telegram_id, message)
