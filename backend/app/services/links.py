# backend/app/services/links.py
# Business logic for Short Links: create one (with collision retry) and look one up.
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Link, short_code_counter
from app.services import short_code

# Anonymous Short Links expire this long after creation (spec).
ANONYMOUS_LIFETIME = timedelta(days=10)

# One collision is about 1 in 3.5 trillion per stored link, so 5 in a row means something is wrong.
MAX_ATTEMPTS = 5


class ShortCodeConflictError(Exception):
    """Every attempt produced a Short Code that already exists. Carries no data on purpose."""


async def create_link(session: AsyncSession, destination_url: str) -> Link:
    for _ in range(MAX_ATTEMPTS):
        counter = await session.scalar(short_code_counter.next_value())
        assert counter is not None  # nextval always returns a number; this only narrows the type
        # ON CONFLICT DO NOTHING returns no row when the code exists, so we can retry cleanly.
        statement = (
            insert(Link)
            .values(
                short_code=short_code.generate_short_code(destination_url, counter),
                destination_url=destination_url,
                # now() is fixed per statement, so this is exactly created_at + 10 days.
                expires_at=func.now() + ANONYMOUS_LIFETIME,
            )
            .on_conflict_do_nothing(index_elements=[Link.short_code])
            .returning(Link)
        )
        link = await session.scalar(statement)
        if link is not None:
            await session.commit()
            return link
    raise ShortCodeConflictError


async def get_link(session: AsyncSession, code: str) -> Link | None:
    return await session.get(Link, code)
