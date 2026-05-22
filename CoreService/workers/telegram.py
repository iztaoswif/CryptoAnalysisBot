import logging
from services.providers import telegram_query_provider
from aiokafka import AIOKafkaConsumer
from services.subscription_orchestrator import SubscriptionOrchestrator


async def run_telegram_worker(
    telegram_query_consumer: AIOKafkaConsumer,
    orchestrator: SubscriptionOrchestrator
) -> None:
    logging.info("Telegram Worker started. Waiting for queries")

    async for query in telegram_query_provider(telegram_query_consumer):
        if query.action_type == "SUBSCRIBE":
            await orchestrator.handle_subscribe(
                query.telegram_id, 
                query.service_id, 
                query.params
            )
        elif query.action_type == "UNSUBSCRIBE":
            await orchestrator.handle_unsubscribe(
                query.telegram_id, 
                query.service_id, 
                query.params
            )
        logging.info(f"Processed {query.action_type} for user {query.telegram_id}")
