# backend/app/dependencies/links.py
# `valid_redirect_target`: loads a Short Link for the redirect and rejects an unknown (404) or
# expired (410) one.
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends

from app.core.database import SessionDep
from app.core.redis import CacheRedisDep
from app.exceptions.links import ShortLinkExpired, ShortLinkNotFound
from app.schemas.link import ShortCode
from app.services import cache as cache_service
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


RedirectTargetDep = Annotated[CachedLink, Depends(valid_redirect_target)]
