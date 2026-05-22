import asyncio
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from contextlib import AsyncExitStack
from services.subscription_helper import SubscriptionHelper
from services.subscription_orchestrator import SubscriptionOrchestrator
from services.notification_manager import NotificationManager
from workers.telegram import run_telegram_worker
from workers.trades import run_trades_worker
from analyzers import ANALYZERS

from db.engine import async_session_factory

from config import (
    TELEGRAM_QUERY_KAFKA_TOPIC,
    ANALYTICS_KAFKA_GROUP_ID,
    BOOTSTRAP_SERVERS,
    TRADES_KAFKA_TOPIC
)
import os
import logging

base_dir = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.join(base_dir, "analytics.log")

logging.basicConfig(
    filename=log_path,
    filemode='w', 
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


async def main() -> None:
    logging.info(f"Starting Analytics Service. Connecting to {BOOTSTRAP_SERVERS}")
    async with AsyncExitStack() as stack:
        notification_producer = await stack.enter_async_context(
            AIOKafkaProducer(
                bootstrap_servers=BOOTSTRAP_SERVERS,
            )
        )
        logging.info("Notification Producer connected.")

        trade_data_consumer = await stack.enter_async_context(
            AIOKafkaConsumer(
                TRADES_KAFKA_TOPIC,
                bootstrap_servers=BOOTSTRAP_SERVERS,
                group_id=ANALYTICS_KAFKA_GROUP_ID,
                #, auto_offset_reset="earliest"
            )
        )
        logging.info(f"Trade Consumer connected to group: {trade_data_consumer._group_id}")

        telegram_query_consumer = await stack.enter_async_context(
            AIOKafkaConsumer(
                TELEGRAM_QUERY_KAFKA_TOPIC,
                bootstrap_servers=BOOTSTRAP_SERVERS,
                group_id=ANALYTICS_KAFKA_GROUP_ID,
            )
        )
        logging.info(f"Telegram Consumer connected to group: {telegram_query_consumer._group_id}")

        helper = SubscriptionHelper(async_session_factory)
        manager = NotificationManager(notification_producer)
        
        orchestrator = SubscriptionOrchestrator(
            subscription_helper=helper,
            notification_manager=manager
        )
        

        async with asyncio.TaskGroup() as task_group:

            task_group.create_task(run_telegram_worker(
                telegram_query_consumer,
                orchestrator
            ))

            task_group.create_task(run_trades_worker(
                trade_data_consumer,
                helper,
                manager,
                ANALYZERS
            ))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logging.critical(f"SYSTEM: Analytics crashed! Error: {e}", exc_info=True)
