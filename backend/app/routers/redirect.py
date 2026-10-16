# backend/app/routers/redirect.py
# Route a Visitor opens: GET /api/v1/urls/{short_code} sends them to the Destination URL (302),
# or answers 404 (unknown code), 410 (expired) or 422 (malformed code).
# The public domain maps /{short_code} to this path (Vercel rewrite, ADR 0004).
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import RedirectResponse

from app.core.db import SessionDep
from app.schemas.link import ShortCode
from app.services import cache

router = APIRouter(prefix="/urls", tags=["redirect"])


@router.get("/{short_code}", status_code=status.HTTP_302_FOUND)
async def redirect(short_code: ShortCode, session: SessionDep) -> RedirectResponse:
    link = await cache.get_redirect_target(session, short_code)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Short Link not found")
    # Checked on every redirect, so Expiry is exact even before the daily cleanup has run.
    if link.expires_at is not None and datetime.now(UTC) >= link.expires_at:
        raise HTTPException(status.HTTP_410_GONE, "Short Link expired")
    # 302, not 301, so browsers do not cache the redirect and every Click reaches us.
    return RedirectResponse(link.destination_url, status_code=status.HTTP_302_FOUND)
