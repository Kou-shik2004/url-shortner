# backend/app/services/clicks.py
# Click counting (ADR 0001): each redirect increments a per-Short-Code counter in the general
# Redis, Click Counts add these pending counts to the flushed total in Postgres, and the flush
# moves the pending counts into Postgres. A deleted or expired Short Link's pending count is
# discarded.
import logging
from typing import cast

import redis
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import Engine, bindparam, update
from sqlalchemy.exc import SQLAlchemyError

from app.exceptions.links import ClickCountsUnavailable
from app.models.link import Link

logger = logging.getLogger(__name__)

_KEY_PREFIX = "clicks:"


def _key(code: str) -> str:
    return f"{_KEY_PREFIX}{code}"


async def record_click(redis: Redis, code: str) -> None:
    try:
        await redis.incr(_key(code))
    except RedisError as error:
        # Click Counts are analytics (ADR 0001): a down general Redis loses this Click but must
        # never stop the Visitor's redirect. "May": after a timeout a hung Redis can still run the
        # INCR once it recovers (redis-py does not retry it, so it is never counted twice).
        logger.warning("general Redis unavailable (%s): Click may be lost: %s", error, code)


async def pending_clicks(redis: Redis, codes: list[str]) -> list[int]:
    """Clicks not yet flushed to Postgres, in the same order as `codes`."""
    try:
        counts = await redis.mget([_key(code) for code in codes])
    except RedisError:
        raise ClickCountsUnavailable from None
    return [int(count) if count is not None else 0 for count in counts]


def discard_pending(sync_redis: redis.Redis, *codes: str) -> None:
    sync_redis.delete(*(_key(code) for code in codes))


def flush_pending(sync_redis: redis.Redis, engine: Engine) -> None:
    """Add every pending count to its Short Link's click_count in Postgres."""
    taken: dict[str, int] = {}
    for key in sync_redis.scan_iter(match=f"{_KEY_PREFIX}*"):
        # GETDEL takes and resets the counter in one step, so a Click that arrives right after
        # lands in a new counter for the next flush: never lost, never counted twice.
        # cast: redis-py types sync and async results together; the sync client returns str | None.
        count = cast("str | None", sync_redis.getdel(key))
        if count is not None:  # None: an overlapping flush took it between SCAN and GETDEL
            taken[key.removeprefix(_KEY_PREFIX)] = int(count)
    if not taken:
        return
    statement = (
        update(Link)
        .where(Link.short_code == bindparam("code"))
        .values(click_count=Link.click_count + bindparam("clicks"))
    )
    try:
        with engine.begin() as conn:
            conn.execute(statement, [{"code": c, "clicks": n} for c, n in taken.items()])
    except SQLAlchemyError:
        # Postgres is down: put the counts back (INCRBY adds to any Clicks counted meanwhile).
        # Beat runs the flush again every FLUSH_INTERVAL, which retries until Postgres is back.
        for code, clicks in taken.items():
            sync_redis.incrby(_key(code), clicks)
        raise
