from os import getenv
from dotenv import load_dotenv

load_dotenv()


TELEGRAM_QUERY_KAFKA_TOPIC = "tg-query"
NOTIFICATIONS_KAFKA_TOPIC = "notifications"
BOT_KAFKA_GROUP_ID = "bot-group"
BOOTSTRAP_SERVERS = "localhost:9092"

BOT_TOKEN = getenv("BOT_TOKEN")
if BOT_TOKEN is None:
    raise RuntimeError("BOT_TOLEN is absent")
