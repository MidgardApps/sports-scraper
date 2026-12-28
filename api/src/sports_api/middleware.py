"""ASGI middleware: a limit for the body, and one reply for every unexpected error."""

import re

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from sports_api.logging import get_logger

# The largest JSON body is the edit of a race with many distances.
MAX_BODY = 1_000_000
# The same as in web/nginx.conf. A PDF between 10 MB and this gets the answer that names the limit.
_MAX_PDF_BODY = 10 * 1024 * 1024
_UPLOAD = re.compile(r"^/api/v1/admin/events/[^/]+/analysis$")


def _problem(status: int, code: str, message: str) -> JSONResponse:
    """Build an answer with the fields of every other error."""
    return JSONResponse(status_code=status, content={"code": code, "message": message})


class BodyLimit:
    """ASGI middleware that refuses a large body, by its header or while it is read."""

    def __init__(self, app: ASGIApp) -> None:
        """Store the downstream app.

        Args:
            app: Downstream ASGI app.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Forward one call, and answer 413 when its body is too large.

        Args:
            scope: ASGI scope.
            receive: ASGI receive channel.
            send: ASGI send channel.
        """
        kind: str = scope["type"]
        if kind != "http":
            await self.app(scope, receive, send)
            return
        is_upload = _UPLOAD.match(str(scope.get("path", ""))) is not None
        limit = _MAX_PDF_BODY if is_upload else MAX_BODY
        refused = _problem(413, "too_large", "the request is too large")
        declared = Headers(scope=scope).get("content-length", "0")
        if declared.isdecimal() and int(declared) > limit:
            await refused(scope, receive, send)
            return
        seen, answered = 0, False

        async def counted() -> Message:
            """Read a part of the body. Past the limit, answer and stop the reader."""
            nonlocal seen, answered
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > limit and not answered:
                answered = True
                await refused(scope, receive, send)
                return {"type": "http.disconnect"}
            return message

        async def watch(message: Message) -> None:
            """Drop what the app sends after the refusal."""
            if not answered:
                await send(message)

        await self.app(scope, counted, watch)


class Unhandled:
    """ASGI middleware that answers an unexpected error and logs only its type.

    The text of a database error holds the values of the row, so it is neither sent nor logged.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Store the downstream app.

        Args:
            app: Downstream ASGI app.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Forward one call, and answer 500 when it raises.

        Args:
            scope: ASGI scope.
            receive: ASGI receive channel.
            send: ASGI send channel.
        """
        started = False

        async def watch(message: Message) -> None:
            """Remember that the answer has begun."""
            nonlocal started
            step: str = message["type"]
            started = started or step == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, watch)
        except Exception as error:
            kind: str = scope["type"]
            get_logger().error("unhandled_error", kind=type(error).__name__)
            if kind == "http" and not started:
                await _problem(500, "internal_error", "something went wrong")(scope, receive, send)
