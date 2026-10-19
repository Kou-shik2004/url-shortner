# backend/app/schemas/link.py
# Request and response models for Short Links, including Destination URL validation.
from datetime import datetime
from typing import Annotated
from urllib.parse import urlparse

from pydantic import AfterValidator, AnyUrl, BaseModel, StringConstraints, UrlConstraints

from app.constants.links import ALPHABET, LENGTH
from app.core.config import links_settings


# Stops a Short Link from pointing at this service, which could loop forever.
def _reject_own_domain(url: AnyUrl) -> AnyUrl:
    assert url.host is not None  # host_required below guarantees it; this only narrows the type
    # "localhost." (trailing dot) is the same host as "localhost", so the dot is ignored.
    if url.host.rstrip(".") == urlparse(links_settings.PUBLIC_BASE_URL).hostname:
        raise ValueError("Destination URL must not point at this service")
    return url


# Only http(s), a host is required, at most 2048 characters (Pydantic checks all three).
DestinationUrl = Annotated[
    AnyUrl,
    UrlConstraints(max_length=2048, allowed_schemes=["http", "https"], host_required=True),
    AfterValidator(_reject_own_domain),
]

# Exactly LENGTH characters from the Short Code alphabet; anything else is rejected with 422.
ShortCode = Annotated[str, StringConstraints(pattern=rf"^[{ALPHABET}]{{{LENGTH}}}$")]


class LinkCreate(BaseModel):
    url: DestinationUrl


class LinkResponse(BaseModel):
    short_code: str
    short_url: str
    destination_url: str
    created_at: datetime
    expires_at: datetime | None


class LinkStatsResponse(BaseModel):
    """One of an Account's Short Links, in the list and in the stats route (spec API table)."""

    short_code: str
    short_url: str
    destination_url: str
    created_at: datetime
    click_count: int
