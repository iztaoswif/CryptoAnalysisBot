import asyncio
import websockets
from typing import AsyncGenerator
import json
from aiokafka import AIOKafkaProducer
from contextlib import AsyncExitStack
from config import TRADES_KAFKA_TOPIC, BOOTSTRAP_SERVERS
from models import TradeData
import os
import logging

base_dir = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.join(base_dir, 'collector.log')

logging.basicConfig(
    filename=log_path,
    filemode='w',
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)


async def send_to_analytics(
    producer: AIOKafkaProducer,
    trade_data: TradeData,
) -> None:
    serialized_data = trade_data.model_dump_json().encode("utf-8")

    #POSSIBLE HOT PARTITION PROBLEM HERE IN THE FUTURE
    serialized_key = TradeData.symbol.encode("utf-8")

    await producer.send_and_wait(
        TRADES_KAFKA_TOPIC,
        serialized_data,
        serialized_key
    )


def _construct_uri(
    symbols: list[str]
) -> str:
    uri = "wss://stream.binance.com:9443/stream?streams="
    uri += '/'.join(symbol.lower() + "@trade" for symbol in symbols)
    return uri


async def _receive_from_uri(
    uri: str
) -> AsyncGenerator[TradeData, None]:
    async with websockets.connect(uri) as websocket:
        logging.info(f"Connected to URI: <{uri}>")
        async for message in websocket:
            try:
                data = json.loads(message)
                yield TradeData(
                    symbol=data["s"],
                    price=float(data["p"]),
                    timestamp=data["T"]
                )
            except (KeyError, ValueError) as e:
                logging.warning(f"Skipping malformed message: {e}. Raw: {message}")


async def get_trade_data(
    symbols: list[str]
) -> AsyncGenerator[TradeData, None]:
    RETRY_DELAY = 5
    uri = _construct_uri(symbols)
    while True:
        try:
            async for trade_data in _receive_from_uri(uri):
                yield trade_data

        except Exception as e:
            logging.error(f"WebSocket error: {e}. Reconnecting in {RETRY_DELAY}s...")
            await asyncio.sleep(RETRY_DELAY)


async def main() -> None:
    async with AsyncExitStack() as stack:
        logging.debug("Entered AsyncExitStack")
        producer = await stack.enter_async_context(
            AIOKafkaProducer(
                bootstrap_servers=BOOTSTRAP_SERVERS
            )
        )

        logging.debug("Initialized producer with value serializer")

        #TODO: ADD MORE SYMBOLS
        async for trade_data in get_trade_data(["BTCUSDT"]):
            await send_to_analytics(producer, trade_data)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logging.critical(f"SYSTEM: Collector crashed! Error: {e}", exc_info=True)
