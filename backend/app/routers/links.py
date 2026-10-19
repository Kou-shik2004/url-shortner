# backend/app/routers/links.py
# Short Link routes under /api/v1/urls:
# - POST /urls creates a Short Link, owned by the Account when a Bearer token is sent.
# - GET /urls lists the signed-in Account's Short Links, newest first.
# - GET /urls/{short_code}/stats shows one of the signed-in Account's Short Links.
# - GET /urls/{short_code} is the route a Visitor opens: 302 to the Destination URL. The public
#   domain maps /{short_code} to this path (Vercel rewrite, ADR 0004).
from fastapi import APIRouter, status
from fastapi.responses import RedirectResponse

from app.core.database import SessionDep
from app.dependencies.auth import CurrentAccountDep, OptionalAccountDep
from app.dependencies.links import OwnedLinkDep, RedirectTargetDep
from app.models.link import Link
from app.schemas.error import ErrorResponse
from app.schemas.link import LinkCreate, LinkResponse, LinkStatsResponse
from app.services import links as links_service

router = APIRouter(prefix="/urls", tags=["urls"])

_UNAUTHORIZED = {"model": ErrorResponse, "description": "Not signed in or token rejected"}


def _to_stats(link: Link) -> LinkStatsResponse:
    return LinkStatsResponse(
        short_code=link.short_code,
        short_url=links_service.short_url(link.short_code),
        destination_url=link.destination_url,
        created_at=link.created_at,
        click_count=link.click_count,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create a Short Link",
    description="Shortens an http(s) Destination URL of at most 2048 characters. "
    "Without a token the Short Link is anonymous and expires 10 days after creation; with a "
    "Bearer token it belongs to the Account and never expires.",
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErrorResponse,
            "description": "A token was sent but rejected",
        },
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "model": ErrorResponse,
            "description": "No unique Short Code after several attempts",
        },
    },
)
async def create_link(
    body: LinkCreate, session: SessionDep, account: OptionalAccountDep
) -> LinkResponse:
    account_id = account.id if account is not None else None
    link = await links_service.create_link(session, str(body.url), account_id)
    return LinkResponse(
        short_code=link.short_code,
        short_url=links_service.short_url(link.short_code),
        destination_url=link.destination_url,
        created_at=link.created_at,
        expires_at=link.expires_at,
    )


@router.get(
    "",
    summary="List my Short Links",
    description="The signed-in Account's Short Links, newest first, with their Click Counts.",
    responses={status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED},
)
async def list_links(account: CurrentAccountDep, session: SessionDep) -> list[LinkStatsResponse]:
    return [_to_stats(link) for link in await links_service.list_account_links(session, account.id)]


@router.get(
    "/{short_code}/stats",
    summary="One of my Short Links",
    description="A Short Link of the signed-in Account with its Click Count. Another Account's "
    "Short Link, or an anonymous one, is 404 like an unknown Short Code. A malformed Short Code "
    "is 422.",
    responses={
        status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "Unknown Short Code, or not this Account's Short Link",
        },
    },
)
async def link_stats(link: OwnedLinkDep) -> LinkStatsResponse:
    return _to_stats(link)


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
