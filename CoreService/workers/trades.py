import logging
from aiokafka import AIOKafkaConsumer
from services.providers import trade_data_provider
from services.notification_manager import NotificationManager
from services.subscription_helper import SubscriptionHelper
from analyzers import TradeAnalyzer

logger = logging.getLogger(__name__)


async def run_trades_worker(
    trade_data_consumer: AIOKafkaConsumer,
    subscription_helper: SubscriptionHelper,
    notificator: NotificationManager,
    analyzers: dict[int, TradeAnalyzer]
) -> None:
    async for trade_data in trade_data_provider(trade_data_consumer):
        for service_id, analyzer in analyzers.items():
            if not analyzer.analyze(trade_data):
                continue

            recipients = await subscription_helper.get_recipients(
                service_id, 
                trade_data
            )

            if not recipients:
                continue

            message = f"SPIKE: {trade_data.symbol} is moving! Price: {trade_data.price}"
            for recipient in recipients:
                await notificator.send(recipient, message)
