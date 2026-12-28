"""Callers for the tests: an operator, a reader, and a signed-in person."""

from datetime import UTC, datetime, timedelta

from callapi import call
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from sports_api.access import _hash
from sports_api.guard import PLAIN_COOKIE
from sports_api.models import AccessToken, LoginSession
from sports_api.schema_access import NewTokenOut

OPERATOR = {"Authorization": "Bearer operator-of-the-tests"}
READER = {"Authorization": "Bearer reader-of-the-tests"}
# The address of the settings of the tests, which a browser sends with every change.
ORIGIN = {"Origin": "http://127.0.0.1:5173"}


def add_callers(session: Session) -> None:
    """Store the tokens of ``OPERATOR`` and ``READER``."""
    for role in ("operator", "reader"):
        session.add(
            AccessToken(
                token_hash=_hash(f"{role}-of-the-tests"),
                kind="program",
                role=role,
                name=role,
                created_at=datetime.now(UTC),
            )
        )
    session.commit()


def cookies_of(session: Session, name: str, *, is_operator: bool = False) -> dict[str, str]:
    """Sign a person in, and return the cookies of the browser."""
    session.add(
        LoginSession(
            token_hash=_hash(f"session of {name}"),
            subject=name,
            name=name,
            role="operator" if is_operator else "reader",
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    session.commit()
    return {PLAIN_COOKIE: f"session of {name}"}


def made_token(client: TestClient, path: str, name: str) -> NewTokenOut:
    """Make a token or a link as the signed-in person."""
    reply = call(client, "POST", path, headers=ORIGIN, body={"name": name})
    return NewTokenOut.model_validate_json(reply.content)
