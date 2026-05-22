from pydantic import BaseModel
from typing import Any


class TradeData(BaseModel):
    symbol: str
    price: float
    timestamp: int


class NotificationData(BaseModel):
    text_content: str
    telegram_id: int


class TelegramQueryData(BaseModel):
    service_id: int
    telegram_id: int
    action_type: str
    params: dict[str, Any]
