# backend/tests/test_app.py
# Tests for the assembled FastAPI app.
from app.main import create_app


def test_every_route_lives_under_api_v1() -> None:
    # The routes of the spec's API table; none may sit outside /api/v1 and none may be missing.
    assert set(create_app().openapi()["paths"]) == {
        "/api/v1/auth/signup",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/health",
        "/api/v1/urls",
        "/api/v1/urls/{short_code}",
    }
