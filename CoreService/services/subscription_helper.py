import logging
from typing import Any
from models import TradeData
from subscription_strategies import (
    BaseSubscriptionStrategy,
    SpikesSubscriptionStrategy
)


class SubscriptionHelper:
    def __init__(
        self,
        session_factory
    ) -> None:
        self.session_factory = session_factory
        self._strategies: dict[int, BaseSubscriptionStrategy] = {
            1: SpikesSubscriptionStrategy()
        }

    def _get_strategy(
        self,
        service_id: int
    ) -> BaseSubscriptionStrategy:
        try:
            return self._strategies[service_id]
        except KeyError:
            raise ValueError(f"Unknown service_id: {service_id}")

    async def subscribe(
        self,
        telegram_id: int,
        service_id: int,
        params: dict[str, Any]
    ) -> str:
        strategy = self._get_strategy(service_id)

        async with self.session_factory() as session:
            try:
                message = await strategy.subscribe(
                    session,
                    telegram_id,
                    params
                )
                await session.commit()
                return message
            except Exception as e:
                await session.rollback()
                raise e
            

    async def unsubscribe(
        self,
        telegram_id: int,
        service_id: int,
        params: dict[str, Any]
    ) -> str:
        strategy = self._get_strategy(service_id)

        async with self.session_factory() as session:
            message = await strategy.unsubscribe(
                session,
                telegram_id,
                params
            )
            await session.commit()
            return message

    async def get_recipients(
        self,
        service_id: int,
        trade: TradeData
    ) -> list[int]:
        strategy = self._get_strategy(service_id)
        async with self.session_factory() as session:
            return await strategy.get_recipients(session, trade)
