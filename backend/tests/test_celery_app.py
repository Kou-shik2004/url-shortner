# backend/tests/test_celery_app.py
# The Celery broker over TLS (ticket 13): the free general Redis (Aiven Valkey) only accepts
# rediss:// connections, and Celery refuses a rediss:// broker unless ssl_cert_reqs is set
# (https://docs.celeryq.dev/en/stable/userguide/configuration.html, "Redis backend settings").
import ssl

import pytest

from app.core.celery_app import broker_use_ssl


def test_rediss_broker_requires_a_verified_certificate() -> None:
    assert broker_use_ssl("rediss://default:secret@valkey.example.com:12345/0") == {
        "ssl_cert_reqs": ssl.CERT_REQUIRED
    }


@pytest.mark.parametrize(
    "url",
    [
        "redis://redis:6379/0",
        "redis://default:secret@valkey.example.com:12345/0",
        # Only the scheme decides, not a "rediss" that appears elsewhere in the URL.
        "redis://rediss.example.com:6379/0",
    ],
)
def test_plain_redis_broker_has_no_tls_options(url: str) -> None:
    assert broker_use_ssl(url) is None
