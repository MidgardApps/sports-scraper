"""Every route needs a login or a token."""

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from callapi import call, code_of, fields_of, items_of
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import OPERATOR, ORIGIN, READER, cookies_of
from sports_api.access import Identity, open_login, person_of
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.schema_access import NewTokenOut
from sports_api.tokens import run

_OPEN = {"/api/v1/health", "/api/v1/auth/login", "/api/v1/auth/callback"}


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


def test_the_health_says_little_to_a_stranger(client: TestClient) -> None:
    """A health check needs no login, and learns nothing about the catalog."""
    stranger = fields_of(call(client, "GET", "/api/v1/health"))
    assert stranger == {"database": "ok", "adapters": {}}
    assert "events_total" in fields_of(call(client, "GET", "/api/v1/health", headers=READER))


def test_a_change_with_a_cookie_has_to_come_from_the_app(
    client: TestClient, session: Session
) -> None:
    """Another site can make the browser send the cookie, and cannot choose the origin."""
    client.cookies.update(cookies_of(session, "Ana", is_operator=True))
    path = "/api/v1/admin/tokens"
    evil = {"Origin": "https://evil.example.org"}
    for headers in ({}, evil):
        reply = call(client, "POST", path, headers=headers, body={"name": "skadi"})
        assert (reply.status_code, code_of(reply)) == (403, "cross_site")
    assert call(client, "GET", path, headers=evil).status_code == 200
    assert call(client, "POST", path, headers=ORIGIN, body={"name": "skadi"}).status_code == 201


def _made(client: TestClient, path: str, name: str) -> NewTokenOut:
    """Make a token or a link as the signed-in person."""
    reply = call(client, "POST", path, headers=ORIGIN, body={"name": name})
    return NewTokenOut.model_validate_json(reply.content)


def test_an_operator_makes_a_token(client: TestClient, session: Session) -> None:
    """Its text is shown once, and the list says when it was used."""
    client.cookies.update(cookies_of(session, "Ana", is_operator=True))
    new = _made(client, "/api/v1/admin/tokens", "skadi")
    assert (new.token.owner_name, new.token.is_operator) == ("Ana", False)
    program = TestClient(client.app, headers={"Authorization": f"Bearer {new.secret}"})
    for path in ("/api/v1/events", "/api/v1/calendar/events.ics"):
        assert call(program, "GET", path).status_code == 200
    listed = call(client, "GET", "/api/v1/admin/tokens")
    assert new.secret not in listed.text
    used = next(item for item in items_of(listed) if item["name"] == "skadi")
    assert used["last_used_on"] is not None


def test_a_deleted_token_stops_at_once(client: TestClient, session: Session) -> None:
    """The operator deletes it by its id."""
    client.cookies.update(cookies_of(session, "Ana", is_operator=True))
    new = _made(client, "/api/v1/admin/tokens", "skadi")
    path = f"/api/v1/admin/tokens/{new.token.id}"
    codes = [call(client, "DELETE", path, headers=ORIGIN).status_code for _ in range(2)]
    assert codes == [204, 404]
    program = TestClient(client.app, headers={"Authorization": f"Bearer {new.secret}"})
    assert call(program, "GET", "/api/v1/events").status_code == 401


def test_a_program_cannot_make_a_token_that_outlives_it(client: TestClient) -> None:
    """Also not a token of an operator."""
    body = {"name": "more"}
    for path in ("/api/v1/admin/tokens", "/api/v1/calendar/links"):
        assert code_of(call(client, "POST", path, headers=OPERATOR, body=body)) == "person_needed"


def _feed(client: TestClient, key: str, path: str = "/api/v1/calendar/events.ics") -> int:
    """Read as a calendar app does, with the key in the address."""
    return call(TestClient(client.app), "GET", path, params={"key": key}).status_code


def test_a_calendar_link_opens_only_the_calendar(client: TestClient, session: Session) -> None:
    """Its key is no token of a program."""
    client.cookies.update(cookies_of(session, "Ana"))
    link = _made(client, "/api/v1/calendar/links", "phone")
    assert _feed(client, link.secret) == 200
    assert _feed(client, link.secret, "/api/v1/calendar/enrollments.ics") == 200
    assert _feed(client, "guess") == 401
    assert _feed(client, link.secret, "/api/v1/events") == 401
    bearer = {"Authorization": f"Bearer {link.secret}"}
    stranger = TestClient(client.app)
    assert call(stranger, "GET", "/api/v1/events", headers=bearer).status_code == 401


def test_only_its_owner_sees_and_deletes_a_link(client: TestClient, session: Session) -> None:
    """Another person learns nothing about it."""
    client.cookies.update(cookies_of(session, "Ana"))
    link = _made(client, "/api/v1/calendar/links", "phone")
    other = TestClient(client.app, cookies=cookies_of(session, "Rui"))
    path = f"/api/v1/calendar/links/{link.token.id}"
    assert items_of(call(other, "GET", "/api/v1/calendar/links")) == []
    assert call(other, "DELETE", path, headers=ORIGIN).status_code == 404
    assert len(items_of(call(client, "GET", "/api/v1/calendar/links"))) == 1
    assert call(client, "DELETE", path, headers=ORIGIN).status_code == 204
    assert _feed(client, link.secret) == 401


def test_a_person_has_a_bounded_number_of_links(client: TestClient, session: Session) -> None:
    """The list has no pages, so it has a limit."""
    client.cookies.update(cookies_of(session, "Ana"))
    path = "/api/v1/calendar/links"
    codes = [
        call(client, "POST", path, headers=ORIGIN, body={"name": "phone"}).status_code
        for _ in range(21)
    ]
    assert codes == [201] * 20 + [409]


def test_the_command_line_makes_the_first_token(
    client: TestClient, session: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    """Before anybody can sign in."""
    secret = run(session, ["add", "skadi"])
    bearer = {"Authorization": f"Bearer {secret}"}
    assert call(client, "GET", "/api/v1/events", headers=bearer).status_code == 200
    assert call(client, "GET", "/api/v1/admin/runs", headers=bearer).status_code == 403
    strong = {"Authorization": f"Bearer {run(session, ['add', 'gate', '--operator'])}"}
    assert call(client, "GET", "/api/v1/admin/runs", headers=strong).status_code == 200
    line = next(text for text in run(session, ["list"]).splitlines() if "  skadi  " in text)
    assert run(session, ["delete", line.split()[0]]) == "deleted"
    assert call(client, "GET", "/api/v1/events", headers=bearer).status_code == 401
    with pytest.raises(SystemExit, match="no token"):
        run(session, ["delete", line.split()[0]])
    with pytest.raises(SystemExit):
        run(session, ["delete", "nothing"])
    assert "invalid UUID" in capsys.readouterr().err


def test_the_command_line_signs_everybody_out(client: TestClient, session: Session) -> None:
    """Every cookie stops working, and a token goes on."""
    now = datetime.now(UTC)
    cookies = [open_login(session, Identity(name, False, name), now) for name in ("ana", "rui")]
    secret = run(session, ["add", "skadi"])
    assert run(session, ["sign-out"]) == "2 logins ended"
    assert [person_of(session, cookie, now) for cookie in cookies] == [None, None]
    bearer = {"Authorization": f"Bearer {secret}"}
    assert call(client, "GET", "/api/v1/events", headers=bearer).status_code == 200
