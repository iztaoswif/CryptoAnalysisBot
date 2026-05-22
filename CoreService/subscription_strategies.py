from abc import ABC, abstractmethod
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.models import subscriptions
from repositories.spikes import delete_subscriber, insert_subscriber
from models import TradeData
from typing import Any


class BaseSubscriptionStrategy(ABC):
    @abstractmethod
    async def subscribe(
        self,
        session: AsyncSession,
        telegram_id: int,
        params: dict[str, Any]
    ) -> str:
        ...

    @abstractmethod
    async def unsubscribe(
        self,
        session: AsyncSession,
        telegram_id: int,
        params: dict[str, Any]
    ) -> str:
        ...

    @abstractmethod
    async def get_recipients(
        self,
        session: AsyncSession,
        trade: TradeData
    ) -> list[int]:
        ...


class SpikesSubscriptionStrategy(BaseSubscriptionStrategy):
    SERVICE_ID = 1

    def _validate_params(
        self,
        params: dict[str, Any]
    ) -> None:
        if "symbols" not in params:
            raise ValueError(f"Missing required param: 'symbols'")
        if not isinstance(params["symbols"], list) or not params["symbols"]:
            raise ValueError("'symbols' must be a non-empty list")

    async def subscribe(
        self,
        session: AsyncSession,
        telegram_id: int,
        params: dict[str, Any]
    ) -> str:
        self._validate_params(params)
        result = await insert_subscriber(
            session,
            telegram_id,
            self.SERVICE_ID,
            params
        )
        return result

    async def unsubscribe(
        self,
        session: AsyncSession,
        telegram_id: int,
        params: dict[str, Any]
    ) -> str:
        self._validate_params(params)
        result = await delete_subscriber(
            session,
            telegram_id,
            self.SERVICE_ID,
            params
        )
        return result

    async def get_recipients(
        self,
        session: AsyncSession,
        trade: TradeData
    ) -> list[int]:
        stmt = (
            select(subscriptions.c.telegram_id)
            .where(subscriptions.c.service_id == 1)
            .where(subscriptions.c.params["symbols"].op("?")(trade.symbol))
        )
        result = await session.execute(stmt)
        return [row[0] for row in result.fetchall()]
