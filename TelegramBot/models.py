from pydantic import BaseModel
from typing import Any


class TelegramQueryData(BaseModel):
    service_id: int
    telegram_id: int
    action_type: str #TODO: REPLACE WITH ENUM IN THE FUTURE
    params: dict[str, Any]


class NotificationData(BaseModel):
    text_content: str
    telegram_id: int
