# backend/app/routers/links.py
# Short Link routes under /api/v1/urls:
# - POST /urls creates a Short Link, owned by the Account when a Bearer token is sent.
# - GET /urls lists the signed-in Account's Short Links, newest first.
# - GET /urls/{short_code}/stats shows one of the signed-in Account's Short Links.
# - DELETE /urls/{short_code} queues the deletion of one of the signed-in Account's Short Links.
# - GET /urls/{short_code} is the route a Visitor opens: counts a Click, then 302 to the
#   Destination URL. The public domain maps /{short_code} to this path (Vercel rewrite, ADR 0004).
from fastapi import APIRouter, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse

from app.core.database import SessionDep
from app.core.redis import RedisDep
from app.dependencies.auth import CurrentAccountDep, OptionalAccountDep
from app.dependencies.links import OwnedLinkDep, RedirectTargetDep
from app.dependencies.ratelimit import DEFAULT_LIMIT, REDIRECT_LIMIT, SHORTEN_LIMIT
from app.models.link import Link
from app.schemas.error import ErrorResponse
from app.schemas.link import LinkCreate, LinkResponse, LinkStatsResponse, ShortCode
from app.services import clicks as clicks_service
from app.services import links as links_service
from app.tasks.links import delete_link as delete_link_task

router = APIRouter(prefix="/urls", tags=["urls"])

_UNAUTHORIZED = {"model": ErrorResponse, "description": "Not signed in or token rejected"}
_NOT_OWNED = {
    "model": ErrorResponse,
    "description": "Unknown Short Code, or not this Account's Short Link",
}
_CLICK_COUNTS_UNAVAILABLE = {
    "model": ErrorResponse,
    "description": "The general Redis is down, so Click Counts cannot be read",
}


def _to_stats(link: Link, pending: int) -> LinkStatsResponse:
    return LinkStatsResponse(
        short_code=link.short_code,
        short_url=links_service.short_url(link.short_code),
        destination_url=link.destination_url,
        created_at=link.created_at,
        # Flushed total plus the Clicks still waiting in Redis, so the number is current.
        click_count=link.click_count + pending,
    )


@router.post(
    "",
    dependencies=[SHORTEN_LIMIT],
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
    dependencies=[DEFAULT_LIMIT],
    summary="List my Short Links",
    description="The signed-in Account's Short Links, newest first, with their Click Counts "
    "(flushed total plus Clicks not yet flushed, so the number is current).",
    responses={
        status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED,
        status.HTTP_503_SERVICE_UNAVAILABLE: _CLICK_COUNTS_UNAVAILABLE,
    },
)
async def list_links(
    account: CurrentAccountDep, session: SessionDep, redis: RedisDep
) -> list[LinkStatsResponse]:
    links = await links_service.list_account_links(session, account.id)
    pending = await clicks_service.pending_clicks(redis, [link.short_code for link in links])
    return [_to_stats(link, count) for link, count in zip(links, pending, strict=True)]


@router.get(
    "/{short_code}/stats",
    dependencies=[DEFAULT_LIMIT],
    summary="One of my Short Links",
    description="A Short Link of the signed-in Account with its current Click Count. Another "
    "Account's Short Link, or an anonymous one, is 404 like an unknown Short Code. A malformed "
    "Short Code is 422.",
    responses={
        status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: _NOT_OWNED,
        status.HTTP_503_SERVICE_UNAVAILABLE: _CLICK_COUNTS_UNAVAILABLE,
    },
)
async def link_stats(link: OwnedLinkDep, redis: RedisDep) -> LinkStatsResponse:
    [pending] = await clicks_service.pending_clicks(redis, [link.short_code])
    return _to_stats(link, pending)


@router.delete(
    "/{short_code}",
    dependencies=[DEFAULT_LIMIT],
    status_code=status.HTTP_202_ACCEPTED,
    summary="Delete one of my Short Links",
    description="Queues the deletion and answers at once. The Short Link may keep redirecting for "
    "a few seconds until the background task has removed it. Another Account's Short Link, or an "
    "anonymous one, is 404 like an unknown Short Code. A malformed Short Code is 422.",
    responses={
        status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: _NOT_OWNED,
    },
)
async def delete_link(link: OwnedLinkDep) -> Response:
    # delay() publishes with a sync Redis client, so it runs in the threadpool, off the event loop.
    await run_in_threadpool(delete_link_task.delay, link.short_code)
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.get(
    "/{short_code}",
    dependencies=[REDIRECT_LIMIT],
    status_code=status.HTTP_302_FOUND,
    summary="Open a Short Link",
    description="Redirects to the Destination URL and counts one Click. A malformed Short Code "
    "is 422.",
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Unknown Short Code"},
        status.HTTP_410_GONE: {"model": ErrorResponse, "description": "Short Link expired"},
    },
)
async def redirect(
    short_code: ShortCode, link: RedirectTargetDep, redis: RedisDep
) -> RedirectResponse:
    # Counted only here, after the dependency passed, so 404/410/422 never count a Click.
    await clicks_service.record_click(redis, short_code)
    # 302, not 301, so browsers do not cache the redirect and every Click reaches us.
    return RedirectResponse(link.destination_url, status_code=status.HTTP_302_FOUND)
