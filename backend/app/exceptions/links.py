# backend/app/exceptions/links.py
# Links errors, raised by the links service and dependencies and sent as HTTP responses.
from app.constants.links import ErrorCode
from app.exceptions.base import Gone, NotFound, ServerError, ServiceUnavailable


class ShortLinkNotFound(NotFound):
    DETAIL = ErrorCode.SHORT_LINK_NOT_FOUND


class ShortLinkExpired(Gone):
    DETAIL = ErrorCode.SHORT_LINK_EXPIRED


class ShortCodeConflict(ServerError):
    """Every attempt produced a Short Code that already exists. The unique key stopped a
    duplicate, so this is a server-side failure (5xx)."""

    DETAIL = ErrorCode.SHORT_CODE_CONFLICT


class ClickCountsUnavailable(ServiceUnavailable):
    """The general Redis is down, so the pending Clicks cannot be read. Showing only the flushed
    total would be a wrong, too-low Click Count, so the request fails instead."""

    DETAIL = ErrorCode.CLICK_COUNTS_UNAVAILABLE
