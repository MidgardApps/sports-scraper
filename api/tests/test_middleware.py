"""The limit for a body, and the answer to an error that nobody expected."""

import asyncio
from collections.abc import Iterator

import pytest
from callapi import call, fields_of
from sqlalchemy.orm import Session
from starlette.testclient import TestClient
from starlette.types import Message, Receive, Scope, Send

from accesskit import READER
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.middleware import MAX_BODY, BodyLimit, Unhandled

_ROW = "Maria Exemplo, 912 345 678"


def _client(settings: Settings, session: Session) -> TestClient:
    """Return a client that sees an error as the outside does."""
    return TestClient(
        create_app(settings, lambda: session), headers=READER, raise_server_exceptions=False
    )


def _too_large(client: TestClient, path: str, size: int) -> bool:
    """Send a body with its length, and return whether it was refused for its size."""
    headers = {"Content-Type": "application/json"}
    return client.post(path, content=b"x" * size, headers=headers).status_code == 413


def test_a_large_body_is_refused(session: Session, settings: Settings) -> None:
    """Only the upload of regulations takes more than one million bytes."""
    client = _client(settings, session)
    upload = "/api/v1/admin/events/00000000-0000-0000-0000-000000000000/analysis"
    assert _too_large(client, "/api/v1/submissions", MAX_BODY + 1)
    assert not _too_large(client, "/api/v1/submissions", MAX_BODY)
    assert not _too_large(client, upload, 10_400_000)
    assert _too_large(client, upload, 10_500_000)


def test_an_address_with_a_slash_too_many_is_not_a_redirect(
    session: Session, settings: Settings
) -> None:
    """The web proxy speaks http, so a redirect that the API writes would leave HTTPS."""
    client = _client(settings, session)
    for path in ("/api/v1/health/", "/api/v1/events/"):
        assert client.get(path, follow_redirects=False).status_code == 404


def test_a_body_without_a_length_is_counted(session: Session, settings: Settings) -> None:
    """A client can leave the length out and never stop sending."""
    sent = 0

    def endless() -> Iterator[bytes]:
        """Send until somebody stops reading, or 40 parts."""
        nonlocal sent
        for _ in range(40):
            sent += 1
            yield b"x" * 100_000

    answer = _client(settings, session).post("/api/v1/submissions", content=endless())
    assert answer.status_code == 413
    assert fields_of(answer) == {"code": "too_large", "message": "the request is too large"}
    assert answer.headers["x-content-type-options"] == "nosniff"


def _run(app: Unhandled | BodyLimit, scope: Scope) -> list[Message]:
    """Call the middleware without a server, and return what it sent."""
    sent: list[Message] = []

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    return sent


def test_the_start_of_the_server_has_no_body() -> None:
    """Only a request is counted."""
    seen: list[str] = []

    async def app(scope: Scope, _receive: Receive, _send: Send) -> None:
        seen.append(scope["type"])

    assert _run(BodyLimit(app), {"type": "lifespan"}) == []
    assert seen == ["lifespan"]


@pytest.mark.parametrize("path", ["/api/v1/docs", "/api/v1/openapi.json"])
def test_the_documents_are_closed_in_production(
    session: Session, settings: Settings, path: str
) -> None:
    """The contract is a file of the repository. The live copy is a help for development."""
    here = settings.model_copy(update={"environment": "production"})
    assert call(_client(here, session), "GET", path).status_code == 404
    here = settings.model_copy(update={"environment": "development"})
    assert call(_client(here, session), "GET", path).status_code == 200
