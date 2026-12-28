"""Private calendar links that their owner can take back."""

import pytest
from callapi import call, items_of
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import ORIGIN, cookies_of, made_token
from sports_api.app import create_app
from sports_api.config import Settings


@pytest.fixture(name="client")
def _client(settings: Settings, session: Session) -> TestClient:
    """A caller without any credential."""
    _ = session
    return TestClient(create_app(settings), follow_redirects=False)


def _feed(client: TestClient, key: str, path: str = "/api/v1/calendar/events.ics") -> int:
    """Read as a calendar app does, with the key in the address."""
    return call(TestClient(client.app), "GET", path, params={"key": key}).status_code


def test_a_calendar_link_opens_only_the_calendar(client: TestClient, session: Session) -> None:
    """Its key is no token of a program."""
    client.cookies.update(cookies_of(session, "Ana"))
    link = made_token(client, "/api/v1/calendar/links", "phone")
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
    link = made_token(client, "/api/v1/calendar/links", "phone")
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
