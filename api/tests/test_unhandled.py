"""The answer to an error that nobody expected."""

import asyncio

import pytest
from callapi import call, code_of
from sqlalchemy.orm import Session
from starlette.testclient import TestClient
from starlette.types import Message, Receive, Scope, Send
from structlog.testing import capture_logs

from accesskit import READER
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.middleware import BodyLimit, Unhandled

_ROW = "Maria Exemplo, 912 345 678"


def _client(settings: Settings, session: Session) -> TestClient:
    """Return a client that sees an error as the outside does."""
    return TestClient(
        create_app(settings, lambda: session), headers=READER, raise_server_exceptions=False
    )


def test_an_unexpected_error_says_nothing(
    session: Session, settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The values of the row stay out of the answer and out of the log."""

    def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError(_ROW)

    monkeypatch.setattr(session, "execute", broken)
    monkeypatch.setattr(session, "scalar", broken)
    monkeypatch.setattr(session, "scalars", broken)
    with capture_logs() as logs:
        answer = call(_client(settings, session), "GET", "/api/v1/events")
    assert (answer.status_code, code_of(answer)) == (500, "internal_error")
    assert answer.headers["x-content-type-options"] == "nosniff"
    assert logs == [{"event": "unhandled_error", "kind": "RuntimeError", "log_level": "error"}]
    assert _ROW not in answer.text


def _run(app: Unhandled | BodyLimit, scope: Scope) -> list[Message]:
    """Call the middleware without a server, and return what it sent."""
    sent: list[Message] = []

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    return sent


def test_an_answer_that_has_begun_is_not_answered_twice() -> None:
    """The connection ends. A second start would break the protocol."""

    async def half(_scope: Scope, _receive: Receive, send: Send) -> None:
        await send({"type": "http.response.start", "status": 200, "headers": []})
        raise RuntimeError(_ROW)

    sent = _run(Unhandled(half), {"type": "http"})
    assert [message["type"] for message in sent] == ["http.response.start"]
