# backend/app/services/links.py
# Business logic for Short Links: create one (with collision retry), look one up, list an
# Account's Short Links, and build the public Short Link URL.
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.links import ANONYMOUS_LIFETIME, MAX_ATTEMPTS
from app.core.config import links_settings
from app.exceptions.links import ShortCodeConflict
from app.models.link import Link, short_code_counter
from app.services import short_code


async def create_link(session: AsyncSession, destination_url: str, account_id: int | None) -> Link:
    """An Account's Short Link never expires; an anonymous one (account_id None) does."""
    for _ in range(MAX_ATTEMPTS):
        counter = await session.scalar(short_code_counter.next_value())
        assert counter is not None  # nextval always returns a number; this only narrows the type
        # ON CONFLICT DO NOTHING returns no row when the code exists, so we can retry cleanly.
        statement = (
            insert(Link)
            .values(
                short_code=short_code.generate_short_code(destination_url, counter),
                destination_url=destination_url,
                account_id=account_id,
                # now() is fixed per statement, so this is exactly created_at + 10 days.
                expires_at=func.now() + ANONYMOUS_LIFETIME if account_id is None else None,
            )
            .on_conflict_do_nothing(index_elements=[Link.short_code])
            .returning(Link)
        )
        link = await session.scalar(statement)
        if link is not None:
            await session.commit()
            return link
    raise ShortCodeConflict


async def get_link(session: AsyncSession, code: str) -> Link | None:
    return await session.get(Link, code)


async def list_account_links(session: AsyncSession, account_id: int) -> Sequence[Link]:
    statement = select(Link).where(Link.account_id == account_id).order_by(Link.created_at.desc())
    return (await session.scalars(statement)).all()


def short_url(code: str) -> str:
    return f"{links_settings.PUBLIC_BASE_URL.rstrip('/')}/{code}"
