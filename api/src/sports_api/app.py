"""Versioned HTTP API. Every route needs a login or a token, except the health and the login."""

from collections.abc import Callable

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import DataError
from sqlalchemy.orm import Session
from starlette.types import ASGIApp, Receive, Scope, Send

from sports_api import __version__
from sports_api.config import Settings
from sports_api.db import make_engine, make_session_factory
from sports_api.invalid_request import invalid_request, unstorable_value
from sports_api.middleware import BodyLimit, Unhandled
from sports_api.present import ApiError, _api_error
from sports_api.routes import calendar_router, open_router, router
from sports_api.routes_access import access_router
from sports_api.routes_admin import admin_router
from sports_api.routes_layouts import layouts_router
from sports_api.routes_people import links_router, people_router
from sports_api.runtime import Clock, bind, bind_clock, reset, reset_clock
from sports_api.security_headers import SecurityHeaders


class _BindRequest:
    """ASGI middleware that binds settings without reading ``scope`` values."""

    def __init__(
        self,
        app: ASGIApp,
        settings: Settings,
        sessions: Callable[[], Session],
        clock: Clock | None = None,
    ) -> None:
        """Store the downstream app and the values routes need.

        Args:
            app: Downstream ASGI app.
            settings: Process settings.
            sessions: Session factory.
            clock: Optional clock for tests. The system clock when omitted.
        """
        self.app = app
        self._settings = settings
        self._sessions = sessions
        self._clock = clock

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Bind settings for the duration of one call.

        Args:
            scope: ASGI scope. It is forwarded and not read.
            receive: ASGI receive channel.
            send: ASGI send channel.
        """
        settings_token, sessions_token = bind(self._settings, self._sessions)
        clock_token = bind_clock(self._clock)
        try:
            await self.app(scope, receive, send)
        finally:
            reset_clock(clock_token)
            reset(settings_token, sessions_token)


def create_app(
    settings: Settings, factory: Callable[[], Session] | None = None, clock: Clock | None = None
) -> FastAPI:
    """Build the API.

    Args:
        settings: Process settings, already validated.
        factory: Optional session factory for tests.
        clock: Optional clock for tests. Routes read the time from it.

    Returns:
        A FastAPI application.
    """
    # The contract is api/openapi.json. The live copy is a help for development only.
    is_open = settings.environment != "production"
    app = FastAPI(
        title="sports-scraper",
        version=__version__,
        # The web proxy speaks http, so a redirect that drops a slash would leave HTTPS.
        redirect_slashes=False,
        openapi_url="/api/v1/openapi.json" if is_open else None,
        docs_url="/api/v1/docs" if is_open else None,
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origin_list(),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    sessions = factory or make_session_factory(make_engine(settings))
    app.add_middleware(_BindRequest, settings=settings, sessions=sessions, clock=clock)
    app.add_middleware(BodyLimit)
    app.add_middleware(Unhandled)
    app.add_middleware(SecurityHeaders)
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(RequestValidationError, invalid_request)
    app.add_exception_handler(DataError, unstorable_value)
    app.include_router(open_router)
    app.include_router(calendar_router)
    app.include_router(access_router)
    app.include_router(people_router)
    app.include_router(links_router)
    app.include_router(router)
    app.include_router(layouts_router)
    app.include_router(admin_router)
    return app
