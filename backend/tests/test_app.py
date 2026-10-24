# backend/tests/test_app.py
# Tests for the assembled FastAPI app: the route list, and Swagger hidden in production.
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.constants.common import Environment
from app.core.config import Config, settings
from app.main import create_app

DOC_PATHS = ["/docs", "/redoc", "/openapi.json"]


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
        "/api/v1/urls/{short_code}/stats",
    }


def test_the_api_is_called_shorty_in_swagger_and_openapi() -> None:
    # The product is named Shorty; the generated frontend client and Swagger show this title.
    assert create_app().openapi()["info"]["title"] == "Shorty"


@pytest.fixture
def app_in(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], FastAPI]:
    """Build the app as it starts with ENVIRONMENT set to the given value.

    ENVIRONMENT is read once, when create_app() builds the app; it is not a dependency, so
    dependency_overrides cannot reach it and the setting itself is patched.
    """

    def build(environment: str) -> FastAPI:
        monkeypatch.setattr(settings, "ENVIRONMENT", Environment(environment))
        return create_app()

    return build


async def _get(app: FastAPI, path: str) -> int:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return (await client.get(path)).status_code


@pytest.mark.parametrize("path", DOC_PATHS)
async def test_docs_are_served_locally(app_in: Callable[[str], FastAPI], path: str) -> None:
    assert await _get(app_in("local"), path) == 200


@pytest.mark.parametrize("path", DOC_PATHS)
async def test_docs_are_hidden_in_production(app_in: Callable[[str], FastAPI], path: str) -> None:
    assert await _get(app_in("production"), path) == 404


async def test_api_still_works_in_production(app_in: Callable[[str], FastAPI]) -> None:
    assert await _get(app_in("production"), "/api/v1/health") == 200


def test_environment_defaults_to_production(monkeypatch: pytest.MonkeyPatch) -> None:
    # A missing ENVIRONMENT must never expose Swagger on the live site.
    monkeypatch.delenv("ENVIRONMENT")

    assert Config().ENVIRONMENT == "production"
