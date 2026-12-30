"""Every route needs a login or a token."""

import re
from http import HTTPStatus
from pathlib import Path

import pytest
from callapi import call, code_of, fields_of
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import ORIGIN, READER, cookies_of
from sports_api.app import create_app
from sports_api.config import Settings

_OPEN = {
    "/api/v1/health",
    "/api/v1/auth/login",
    "/api/v1/auth/start",
    "/api/v1/auth/callback",
    # The link of a mail stands for the login (test_people.py).
    "/api/v1/account-links/preview",
    "/api/v1/account-links/accept",
}


class _Document(BaseModel):
    """The part of the API document that lists the routes."""

    paths: dict[str, dict[str, object]]


_DOCUMENT = _Document.model_validate_json(Path("openapi.json").read_bytes())
_ROUTES = sorted(
    (method.upper(), re.sub(r"\{[^}]+\}", "00000000-0000-0000-0000-000000000001", path))
    for path, methods in _DOCUMENT.paths.items()
    if path not in _OPEN
    for method in methods
)


@pytest.fixture(name="client")
def _client(settings: Settings, session: Session) -> TestClient:
    """A caller without any credential."""
    _ = session
    return TestClient(create_app(settings), follow_redirects=False)


def test_every_route_refuses_a_stranger(client: TestClient) -> None:
    """The list comes from the API document, so a new route is covered when it is added."""
    assert len(_ROUTES) > 35
    for method, path in _ROUTES:
        assert call(client, method, path).status_code == 401, f"{method} {path}"


def test_every_operator_route_refuses_a_reader(client: TestClient) -> None:
    """With 403, before the body or the id is looked at."""
    guarded = [route for route in _ROUTES if "/admin/" in route[1]]
    assert len(guarded) > 15
    for method, path in guarded:
        reply = call(client, method, path, headers=READER)
        assert (reply.status_code, code_of(reply)) == (403, "forbidden"), f"{method} {path}"


def test_an_operator_reaches_everything_but_the_models_and_the_access(
    client: TestClient, session: Session
) -> None:
    """A new route is for an operator unless it says otherwise, and this list then has to change."""
    client.cookies.update(cookies_of(session, "Rui", "operator"))
    refused = {
        f"{method} {path}"
        for method, path in _ROUTES
        if "/admin/" in path
        and call(client, method, path, headers=ORIGIN).status_code == HTTPStatus.FORBIDDEN
    }
    # The document has real values in place of the names of the parts.
    assert {
        re.sub(r"(models|tokens|people|invitations)/[^/]+", r"\1/*", route) for route in refused
    } == {
        "GET /api/v1/admin/models",
        "PUT /api/v1/admin/models/*",
        "DELETE /api/v1/admin/models/*",
        "POST /api/v1/admin/models/*/test",
        "GET /api/v1/admin/tokens",
        "POST /api/v1/admin/tokens",
        "DELETE /api/v1/admin/tokens/*",
        "GET /api/v1/admin/people",
        "PUT /api/v1/admin/people/*/role",
        "DELETE /api/v1/admin/people/*",
        "POST /api/v1/admin/people/*/password-link",
        "POST /api/v1/admin/people/*/factor-reset",
        "GET /api/v1/admin/invitations",
        "POST /api/v1/admin/invitations",
        "POST /api/v1/admin/invitations/*/send",
        "DELETE /api/v1/admin/invitations/*",
    }


def test_the_health_says_little_to_a_stranger(client: TestClient) -> None:
    """A health check needs no login, and learns nothing about the catalog."""
    stranger = fields_of(call(client, "GET", "/api/v1/health"))
    assert stranger == {"database": "ok", "adapters": {}}
    assert "events_total" in fields_of(call(client, "GET", "/api/v1/health", headers=READER))


def test_a_change_with_a_cookie_has_to_come_from_the_app(
    client: TestClient, session: Session
) -> None:
    """Another site can make the browser send the cookie, and cannot choose the origin."""
    client.cookies.update(cookies_of(session, "Ana", "admin"))
    path = "/api/v1/admin/tokens"
    evil = {"Origin": "https://evil.example.org"}
    for headers in ({}, evil):
        reply = call(client, "POST", path, headers=headers, body={"name": "skadi"})
        assert (reply.status_code, code_of(reply)) == (403, "cross_site")
    assert call(client, "GET", path, headers=evil).status_code == 200
    assert call(client, "POST", path, headers=ORIGIN, body={"name": "skadi"}).status_code == 201
