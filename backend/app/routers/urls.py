# backend/app/routers/urls.py
# HTTP route to create a Short Link: POST /api/v1/urls (the /api/v1 prefix is set in main.py).
from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.core.db import SessionDep
from app.schemas.link import LinkCreate, LinkResponse
from app.services import links

router = APIRouter(prefix="/urls", tags=["urls"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_link(body: LinkCreate, session: SessionDep) -> LinkResponse:
    try:
        link = await links.create_link(session, str(body.url))
    except links.ShortCodeConflictError:
        # Every retry hit an existing code; the unique key stopped a duplicate, so report a 5xx.
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Could not generate a unique Short Code"
        ) from None
    return LinkResponse(
        short_code=link.short_code,
        short_url=f"{settings.public_base_url.rstrip('/')}/{link.short_code}",
        destination_url=link.destination_url,
        created_at=link.created_at,
        expires_at=None,  # Expiry arrives in ticket 03
    )
