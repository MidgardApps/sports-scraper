"""Tokens for programs, made on the page."""

from datetime import UTC, datetime

import pytest
from callapi import call, code_of, items_of
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import OPERATOR, ORIGIN, cookies_of, made_token
from sports_api.access import hash_token
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.models import AccessToken


@pytest.fixture(name="client")
def _client(settings: Settings, session: Session) -> TestClient:
    """A caller without any credential."""
    _ = session
    return TestClient(create_app(settings), follow_redirects=False)


def test_an_admin_makes_a_token(client: TestClient, session: Session) -> None:
    """Its text is shown once, and the list says when it was used."""
    client.cookies.update(cookies_of(session, "Ana", "admin"))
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
    """The admin deletes it by its id."""
    client.cookies.update(cookies_of(session, "Ana", "admin"))
    new = made_token(client, "/api/v1/admin/tokens", "skadi")
    path = f"/api/v1/admin/tokens/{new.token.id}"
    codes = [call(client, "DELETE", path, headers=ORIGIN).status_code for _ in range(2)]
    assert codes == [204, 404]
    program = TestClient(client.app, headers={"Authorization": f"Bearer {new.secret}"})
    assert call(program, "GET", "/api/v1/events").status_code == 401


def test_a_program_cannot_make_a_token_that_outlives_it(
    client: TestClient, session: Session
) -> None:
    """Also not a program with the rights of an operator, or with a role that no program has."""
    session.add(
        AccessToken(
            token_hash=hash_token("program of an admin"),
            kind="program",
            role="admin",
            name="admin",
            created_at=datetime.now(UTC),
        )
    )
    session.commit()
    body = {"name": "more"}
    for path, code in (
        ("/api/v1/admin/tokens", "forbidden"),
        ("/api/v1/calendar/links", "person_needed"),
    ):
        for headers in (OPERATOR, {"Authorization": "Bearer program of an admin"}):
            assert code_of(call(client, "POST", path, headers=headers, body=body)) == code
