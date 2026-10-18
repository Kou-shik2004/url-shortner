# backend/app/routers/links.py
# Short Link routes under /api/v1/urls:
# - POST /urls creates a Short Link.
# - GET /urls/{short_code} is the route a Visitor opens: 302 to the Destination URL. The public
#   domain maps /{short_code} to this path (Vercel rewrite, ADR 0004).
from fastapi import APIRouter, status
from fastapi.responses import RedirectResponse

from app.core.config import links_settings
from app.core.database import SessionDep
from app.dependencies.links import RedirectTargetDep
from app.schemas.error import ErrorResponse
from app.schemas.link import LinkCreate, LinkResponse
from app.services import links as links_service

router = APIRouter(prefix="/urls", tags=["urls"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a Short Link",
    description="Shortens an http(s) Destination URL of at most 2048 characters. "
    "An anonymous Short Link expires 10 days after creation.",
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": ErrorResponse,
            "description": "No unique Short Code after several attempts",
        }
    },
)
async def create_link(body: LinkCreate, session: SessionDep) -> LinkResponse:
    link = await links_service.create_link(session, str(body.url))
    return LinkResponse(
        short_code=link.short_code,
        short_url=f"{links_settings.PUBLIC_BASE_URL.rstrip('/')}/{link.short_code}",
        destination_url=link.destination_url,
        created_at=link.created_at,
        expires_at=link.expires_at,
    )


@router.get(
    "/{short_code}",
    status_code=status.HTTP_302_FOUND,
    summary="Open a Short Link",
    description="Redirects to the Destination URL. A malformed Short Code is 422.",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Unknown Short Code"},
        status.HTTP_410_GONE: {"model": ErrorResponse, "description": "Short Link expired"},
    },
)
async def redirect(link: RedirectTargetDep) -> RedirectResponse:
    # 302, not 301, so browsers do not cache the redirect and every Click reaches us.
    return RedirectResponse(link.destination_url, status_code=status.HTTP_302_FOUND)
