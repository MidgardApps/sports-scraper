"""Tokens that the command line makes, before anybody can sign in."""

from datetime import UTC, datetime

import pytest
from callapi import call
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from sports_api.access import Identity, open_login, person_of
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.tokens import run


@pytest.fixture(name="client")
def _client(settings: Settings, session: Session) -> TestClient:
    """A caller without any credential."""
    _ = session
    return TestClient(create_app(settings), follow_redirects=False)


def test_the_command_line_makes_the_first_token(client: TestClient, session: Session) -> None:
    """Before anybody can sign in."""
    secret = run(session, ["add", "skadi"])
    bearer = {"Authorization": f"Bearer {secret}"}
    assert call(client, "GET", "/api/v1/events", headers=bearer).status_code == 200
    assert call(client, "GET", "/api/v1/admin/runs", headers=bearer).status_code == 403
    strong = {"Authorization": f"Bearer {run(session, ['add', 'gate', '--operator'])}"}
    assert call(client, "GET", "/api/v1/admin/runs", headers=strong).status_code == 200


def test_the_command_line_deletes_a_token(
    client: TestClient, session: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    """By the id that the list shows."""
    bearer = {"Authorization": f"Bearer {run(session, ['add', 'skadi'])}"}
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
    cookies = [open_login(session, Identity(name, "reader", name), now) for name in ("ana", "rui")]
    secret = run(session, ["add", "skadi"])
    # The third one is the admin that every test has.
    assert run(session, ["sign-out"]) == "3 logins ended"
    assert [person_of(session, cookie, now) for cookie in cookies] == [None, None]
    bearer = {"Authorization": f"Bearer {secret}"}
    assert call(client, "GET", "/api/v1/events", headers=bearer).status_code == 200
