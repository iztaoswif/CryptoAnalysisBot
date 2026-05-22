import logging
import pprint
from aiokafka import AIOKafkaConsumer
from typing import AsyncGenerator
from models import TradeData, TelegramQueryData

logger = logging.getLogger(__name__)


async def trade_data_provider(
    consumer: AIOKafkaConsumer
) -> AsyncGenerator[TradeData, None]:
    async for message in consumer:
        assert message.value is not None
        try:
            trade_data = TradeData.model_validate_json(message.value)
            logger.debug(f"Got trade: <{trade_data.symbol}> at <{trade_data.price}>")
            yield trade_data

        except Exception:
            logger.exception(f"Failed to parse trade data. Raw: {message.value}")


async def telegram_query_provider(
    consumer: AIOKafkaConsumer
) -> AsyncGenerator[TelegramQueryData, None]:
    async for message in consumer:
        assert message.value is not None
        try:
            query_data = TelegramQueryData.model_validate_json(message.value)
            logger.debug(f"Got message: <{pprint.pformat(query_data)}> from telegram")
            yield query_data

        except Exception:
            logger.error(f"Failed to parse query data. Raw: {message.value}")
