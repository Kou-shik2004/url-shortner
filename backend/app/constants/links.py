# backend/app/constants/links.py
# Links constants: Short Code shape, Expiry, retry bound, redirect cache, beat schedules and error
# messages.
import string
from datetime import timedelta
from enum import StrEnum

from celery.schedules import crontab

# Short Code: exactly 7 characters of 0-9a-zA-Z (spec).
ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase
LENGTH = 7

# Anonymous Short Links expire this long after creation (spec).
ANONYMOUS_LIFETIME = timedelta(days=10)

# One collision is about 1 in 3.5 trillion per stored link, so 5 in a row means something is wrong.
MAX_ATTEMPTS = 5

# Stored instead of a link when Postgres has no such Short Code, so bots probing random codes
# do not reach Postgres. Short, because a code created later should not 404 for long.
NOT_FOUND_MARKER = "not-found"
NOT_FOUND_TTL = timedelta(seconds=60)

# Beat moves pending Click counts into Postgres this often (spec, ADR 0001). It is also the retry:
# a flush that fails because Postgres is down runs again one interval later.
FLUSH_INTERVAL = timedelta(seconds=60)

# Beat deletes expired Short Links daily (spec) at 00:00 UTC (Celery's default timezone; the hour
# has no requirement). A crontab, not timedelta(days=1): an interval's first run is one interval
# after beat starts, so a beat restarted more often than daily (deploys) would never run it.
CLEANUP_SCHEDULE = crontab(minute=0, hour=0)


class ErrorCode(StrEnum):
    SHORT_LINK_NOT_FOUND = "Short Link not found"
    SHORT_LINK_EXPIRED = "Short Link expired"
    SHORT_CODE_CONFLICT = "Could not generate a unique Short Code"
    CLICK_COUNTS_UNAVAILABLE = "Click Counts are unavailable right now"
