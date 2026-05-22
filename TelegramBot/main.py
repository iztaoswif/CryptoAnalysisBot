import asyncio
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from contextlib import AsyncExitStack
from typing import AsyncGenerator
from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
from aiogram.exceptions import TelegramRetryAfter
from models import (
    TelegramQueryData,
    NotificationData
)
from constants import (
    SERVICE_NAME_TO_ID,
    SUPPORTED_SYMBOLS
)
from config import (
    TELEGRAM_QUERY_KAFKA_TOPIC,
    NOTIFICATIONS_KAFKA_TOPIC,
    BOT_KAFKA_GROUP_ID,
    BOOTSTRAP_SERVERS,
    BOT_TOKEN
)
import os
import logging

base_dir = os.path.dirname(os.path.abspath(__file__))
log_path = os.path.join(base_dir, "telegram_bot.log")

logging.basicConfig(
    filename=log_path,
    filemode='w', 
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


async def send_to_core(
    producer: AIOKafkaProducer,
    telegram_data: TelegramQueryData,
) -> None:
    serialized_data = telegram_data.model_dump_json().encode("utf-8")
    serialized_key = "".encode("utf-8") #TODO: FIX
    
    await producer.send_and_wait(
        TELEGRAM_QUERY_KAFKA_TOPIC,
        serialized_data,
        serialized_key
    )
    logging.info("KAFKA: Query successfully delivered.")


async def get_from_core(
    consumer: AIOKafkaConsumer,
) -> AsyncGenerator[NotificationData, None]:
    logging.info("KAFKA: Notification generator started.")
    async for message in consumer:
        assert message.value is not None
        try:
            yield NotificationData.model_validate_json(message.value)
        except Exception as e:
            logging.error(f"Failed to decode notification: {e}")


async def send_with_retry(
    bot: Bot,
    telegram_id: int,
    text_content: str
) -> None:
    while True:
        try:
            await bot.send_message(telegram_id, text_content)
            return
        except TelegramRetryAfter as e:
            logging.warning(f"Flood control, retrying after {e.retry_after}s")
            await asyncio.sleep(e.retry_after)


async def process_notifications(
    bot,
    consumer: AIOKafkaConsumer,
) -> None:
        logging.info("TASK: Notification loop started.")
        async for data in get_from_core(
            consumer
        ):
            try:
                await send_with_retry(
                    bot,
                    data.telegram_id,
                    data.text_content
                )
            except Exception as e:
                logging.error(f"TASK: Notification loop error: {e}", exc_info=True)


def setup_dispatcher(
    dispatcher: Dispatcher,
    producer: AIOKafkaProducer,
) -> None:

    @dispatcher.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        if message.from_user is None:
            return

        logging.info(f"BOT: User {message.from_user.id} triggered /start")
        await message.answer(
            "Welcome! Available commands:\n\n"
            "/sub spikes BTCUSDT — subscribe to price spike alerts\n"
            "/unsub spikes BTCUSDT — unsubscribe from price spike alerts\n\n"
            f"Supported symbols: {', '.join(SUPPORTED_SYMBOLS)}"
        )

    def _is_command_text_valid(
        command: str,
        service_name: str, 
        args: list[str]
    ) -> bool:
        if command not in ("sub", "unsub"):
            return False
        if service_name != "spikes": #TODO: REFACTOR TO ADD MORE SERVICES
            return False
        if len(args) == 0:
            return False
        seen = set()
        for arg in args:
            if arg not in SUPPORTED_SYMBOLS:
                return False
            if arg in seen:
                return False
            seen.add(arg)
        return True


    @dispatcher.message(Command("sub", "unsub"))
    async def command_sub(message: Message) -> None:
        if message.text is None or message.from_user is None:
            return

        message_parts = message.text.split()
        if len(message_parts) < 3:
            await message.answer(
                "gng🥀💀"
            )
            return

        command = message_parts[0].lstrip("/")
        service_name = message_parts[1]
        args = message_parts[2:]


        if not _is_command_text_valid(
            command,
            service_name,
            args
        ):
            await message.answer(
                "gng🥀💀"
            )
            return

        unknown = None #TODO: CHANGE TO HANDLE UNKNOWN INPUTTED SYMBOLS
        if unknown:
            await message.answer(
                f"Unknown symbols: {', '.join(unknown)}.\n"
                f"Supported: {', '.join(SUPPORTED_SYMBOLS)}"
            )
            return

        action_type = ""
        if command == "sub":
            action_type = "SUBSCRIBE"
        if command == "unsub":
            action_type = "UNSUBSCRIBE"

        data = TelegramQueryData(
            telegram_id=message.from_user.id,
            service_id=SERVICE_NAME_TO_ID[service_name.upper()],
            action_type=action_type,
            params={"symbols": args},
        )
        await send_to_core(
            producer,
            data
        )


async def main() -> None:
    logging.info("SYSTEM: Initializing Telegram Bot Service...")

    async with AsyncExitStack() as stack:
        producer = await stack.enter_async_context(
            AIOKafkaProducer(
                bootstrap_servers=BOOTSTRAP_SERVERS,
            )
        )
        logging.info("SYSTEM: Kafka Producer connected.")

        notifications_consumer = await stack.enter_async_context(
            AIOKafkaConsumer(
                NOTIFICATIONS_KAFKA_TOPIC,
                bootstrap_servers=BOOTSTRAP_SERVERS,
                group_id=BOT_KAFKA_GROUP_ID,
                auto_offset_reset="latest"
            )
        )
        logging.info("SYSTEM: Kafka Consumer connected.")

        if BOT_TOKEN is None:
            raise RuntimeError("Bot token is not initialized")

        bot = Bot(token=BOT_TOKEN)
        dispatcher = Dispatcher()

        setup_dispatcher(dispatcher, producer)

        try:
            async with asyncio.TaskGroup() as tg:
                tg.create_task(process_notifications(
                    bot,
                    notifications_consumer
                ))
                tg.create_task(dispatcher.start_polling(
                    bot,
                    skip_updates=True
                ))
        except* KeyboardInterrupt:
            pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logging.critical(f"SYSTEM: Telegram bot crashed! Error: {e}", exc_info=True)
