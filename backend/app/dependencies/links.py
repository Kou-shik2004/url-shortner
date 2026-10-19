# backend/app/dependencies/links.py
# `valid_redirect_target`: loads a Short Link for the redirect and rejects an unknown (404) or
# expired (410) one.
# `valid_owned_link`: loads one of the signed-in Account's Short Links, 404 for any other.
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends

from app.core.database import SessionDep
from app.core.redis import CacheRedisDep
from app.dependencies.auth import CurrentAccountDep
from app.exceptions.links import ShortLinkExpired, ShortLinkNotFound
from app.models.link import Link
from app.schemas.link import ShortCode
from app.services import cache as cache_service
from app.services import links as links_service
from app.services.cache import CachedLink


async def valid_redirect_target(
    short_code: ShortCode, session: SessionDep, cache_redis: CacheRedisDep
) -> CachedLink:
    link = await cache_service.get_redirect_target(session, cache_redis, short_code)
    if link is None:
        raise ShortLinkNotFound
    # Checked on every redirect, so Expiry is exact even before the daily cleanup has run.
    if link.expires_at is not None and datetime.now(UTC) >= link.expires_at:
        raise ShortLinkExpired
    return link


async def valid_owned_link(
    short_code: ShortCode, account: CurrentAccountDep, session: SessionDep
) -> Link:
    # Read from Postgres: the redirect cache holds neither the owner nor the Click Count.
    link = await links_service.get_link(session, short_code)
    # Another Account's link and an anonymous one (no owner) look exactly like an unknown code,
    # so the response never reveals that they exist.
    if link is None or link.account_id != account.id:
        raise ShortLinkNotFound
    return link


RedirectTargetDep = Annotated[CachedLink, Depends(valid_redirect_target)]
OwnedLinkDep = Annotated[Link, Depends(valid_owned_link)]
