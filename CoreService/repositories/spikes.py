from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import (
    select,
    delete,
    update
)
from sqlalchemy.dialects.postgresql import insert
from typing import Any
from db.models import subscriptions


from sqlalchemy import select, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any


async def insert_subscriber(
    session: AsyncSession,
    user_id: int,
    service_id: int,
    params: dict[str, Any]
) -> str:

    query = (
        select(subscriptions.c.params)
        .where(
            subscriptions.c.user_id == user_id,
            subscriptions.c.service_id == service_id
        )
    )

    result = await session.execute(query)
    old_params = result.scalar_one_or_none()

    new_symbols = set(params["symbols"])

    if old_params is None:
        stmt = insert(subscriptions).values(
            user_id=user_id,
            service_id=service_id,
            params=params
        )

        await session.execute(stmt)

        return f"Added subscription to {', '.join(sorted(new_symbols))}."

    old_symbols = set(old_params["symbols"])

    already_there = old_symbols & new_symbols
    to_add = new_symbols - old_symbols

    if not to_add:
        return "No new symbols to subscribe to."

    updated_symbols = list(old_symbols | new_symbols)

    new_params = {
        **old_params,
        "symbols": updated_symbols
    }

    stmt = (
        update(subscriptions)
        .where(
            subscriptions.c.user_id == user_id,
            subscriptions.c.service_id == service_id
        )
        .values(params=new_params)
    )

    await session.execute(stmt)

    response = f"Added subscription to {', '.join(sorted(to_add))}."

    if already_there:
        response += (
            f"\nCould not subscribe to "
            f"{', '.join(sorted(already_there))} "
            f"(already subscribed)."
        )

    return response


async def delete_subscriber(
    session: AsyncSession,
    user_id: int,
    service_id: int,
    params: dict[str, Any]
) -> str:

    query = (
        select(subscriptions.c.params)
        .where(
            subscriptions.c.user_id == user_id,
            subscriptions.c.service_id == service_id
        )
    )

    result = await session.execute(query)
    old_params = result.scalar_one_or_none()

    if old_params is None:
        return "No active subscriptions."

    old_symbols = set(old_params["symbols"])
    to_remove = set(params["symbols"])

    not_there = to_remove - old_symbols
    actually_removed = to_remove & old_symbols
    remaining_symbols = old_symbols - to_remove

    if not actually_removed:
        return "No symbols to unsubscribe from."

    if not remaining_symbols:

        stmt = (
            delete(subscriptions)
            .where(
                subscriptions.c.user_id == user_id,
                subscriptions.c.service_id == service_id
            )
        )

        await session.execute(stmt)

        return "Removed subscription from all symbols."

    new_params = {
        **old_params,
        "symbols": list(remaining_symbols)
    }

    stmt = (
        update(subscriptions)
        .where(
            subscriptions.c.user_id == user_id,
            subscriptions.c.service_id == service_id
        )
        .values(params=new_params)
    )

    await session.execute(stmt)

    response = (
        f"Removed subscription from "
        f"{', '.join(sorted(actually_removed))}."
    )

    if not_there:
        response += (
            f"\nCould not unsubscribe from "
            f"{', '.join(sorted(not_there))} "
            f"(not subscribed)."
        )

    return response
