"""Callers for the tests: programs with a token, and signed-in people."""

from datetime import UTC, datetime, timedelta

from callapi import call
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from sports_api.access import hash_token
from sports_api.guard import PLAIN_COOKIE
from sports_api.models import AccessToken, LoginSession
from sports_api.roles import Role
from sports_api.schema_access import NewTokenOut

OPERATOR = {"Authorization": "Bearer operator-of-the-tests"}
READER = {"Authorization": "Bearer reader-of-the-tests"}
# The address of the settings of the tests, which a browser sends with every change.
ORIGIN = {"Origin": "http://127.0.0.1:5173"}
# Only a person can be an admin, so this one comes with a cookie.
ADMIN = {"Cookie": f"{PLAIN_COOKIE}=session of the admin", **ORIGIN}


def add_callers(session: Session) -> None:
    """Store the tokens of ``OPERATOR`` and ``READER``, and the session of ``ADMIN``."""
    for role in ("operator", "reader"):
        session.add(
            AccessToken(
                token_hash=hash_token(f"{role}-of-the-tests"),
                kind="program",
                role=role,
                name=role,
                created_at=datetime.now(UTC),
            )
        )
    session.commit()
    cookies_of(session, "the admin", "admin")


def cookies_of(session: Session, name: str, role: Role = "reader") -> dict[str, str]:
    """Sign a person in, and return the cookies of the browser."""
    session.add(
        LoginSession(
            token_hash=hash_token(f"session of {name}"),
            subject=name,
            name=name,
            role=role,
            expires_at=datetime.now(UTC) + timedelta(days=1),
        )
    )
    session.commit()
    return {PLAIN_COOKIE: f"session of {name}"}


def made_token(client: TestClient, path: str, name: str) -> NewTokenOut:
    """Make a token or a link as the signed-in person."""
    reply = call(client, "POST", path, headers=ORIGIN, body={"name": name})
    return NewTokenOut.model_validate_json(reply.content)
