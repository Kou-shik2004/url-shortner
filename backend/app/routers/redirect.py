# backend/app/routers/redirect.py
# Route a Visitor opens: GET /api/v1/urls/{short_code} sends them to the Destination URL (302).
# The public domain maps /{short_code} to this path (Vercel rewrite, ADR 0004).
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import RedirectResponse

from app.core.db import SessionDep
from app.services import links

router = APIRouter(prefix="/urls", tags=["redirect"])


@router.get("/{short_code}", status_code=status.HTTP_302_FOUND)
async def redirect(short_code: str, session: SessionDep) -> RedirectResponse:
    destination_url = await links.get_destination_url(session, short_code)
    if destination_url is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Short Link not found")
    # 302, not 301, so browsers do not cache the redirect and every Click reaches us.
    return RedirectResponse(destination_url, status_code=status.HTTP_302_FOUND)
