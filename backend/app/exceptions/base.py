# backend/app/exceptions/base.py
# Base HTTP errors. Each area's file in exceptions/ subclasses one and sets DETAIL from that
# area's ErrorCode, so services and dependencies raise an error and FastAPI sends the response.
from typing import ClassVar

from fastapi import HTTPException, status


class DetailedHTTPException(HTTPException):
    STATUS_CODE: ClassVar[int] = status.HTTP_500_INTERNAL_SERVER_ERROR
    DETAIL: ClassVar[str] = "Server error"
    HEADERS: ClassVar[dict[str, str] | None] = None

    def __init__(self) -> None:
        super().__init__(status_code=self.STATUS_CODE, detail=self.DETAIL, headers=self.HEADERS)


class ServerError(DetailedHTTPException):
    STATUS_CODE = status.HTTP_500_INTERNAL_SERVER_ERROR


class ServiceUnavailable(DetailedHTTPException):
    """A service the request needs is down for now; the client can try again later."""

    STATUS_CODE = status.HTTP_503_SERVICE_UNAVAILABLE


class NotFound(DetailedHTTPException):
    STATUS_CODE = status.HTTP_404_NOT_FOUND


class Gone(DetailedHTTPException):
    STATUS_CODE = status.HTTP_410_GONE


class Conflict(DetailedHTTPException):
    STATUS_CODE = status.HTTP_409_CONFLICT


class Unauthorized(DetailedHTTPException):
    STATUS_CODE = status.HTTP_401_UNAUTHORIZED


class NotAuthenticated(Unauthorized):
    """401 for a missing or bad Bearer token; the header tells the client to send one."""

    HEADERS: ClassVar[dict[str, str] | None] = {"WWW-Authenticate": "Bearer"}
