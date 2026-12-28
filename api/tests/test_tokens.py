"""Tokens for programs, made on the page."""

import pytest
from callapi import call, code_of, items_of
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import OPERATOR, ORIGIN, cookies_of, made_token
from sports_api.app import create_app
from sports_api.config import Settings


@pytest.fixture(name="client")
def _client(settings: Settings, session: Session) -> TestClient:
    """A caller without any credential."""
    _ = session
    return TestClient(create_app(settings), follow_redirects=False)


def test_an_operator_makes_a_token(client: TestClient, session: Session) -> None:
    """Its text is shown once, and the list says when it was used."""
    client.cookies.update(cookies_of(session, "Ana", is_operator=True))
    new = made_token(client, "/api/v1/admin/tokens", "skadi")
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
    new = made_token(client, "/api/v1/admin/tokens", "skadi")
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
