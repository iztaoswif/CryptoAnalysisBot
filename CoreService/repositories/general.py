from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.models import subscriptions


async def select_subscribers(
    session: AsyncSession,
    service_id: int
) -> list[int]:
    stmt = (
        select(subscriptions.c.user_id)
        .where(subscriptions.c.service_id == service_id)
    )

    result = await session.execute(stmt)
    return list(result.scalars().all())
