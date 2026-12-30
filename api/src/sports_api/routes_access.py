"""Routes of the login, the tokens of programs, and the calendar links."""

import base64
import uuid
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Query, Request
from fastapi.responses import RedirectResponse, Response

from sports_api.access import (
    MAX_CALENDAR_LINKS,
    SESSION_LIFETIME,
    close_login,
    issue_token,
    list_tokens,
    open_login,
    revoke_token,
)
from sports_api.guard import ADMINS, Person, SessionDep, SignedIn, cookie_name, limit_rate
from sports_api.logging import warn
from sports_api.models_access import AccessToken
from sports_api.oidc import Attempt, Login, LoginFailed, NoAccess, connect
from sports_api.present import ApiError
from sports_api.runtime import current_settings, current_time
from sports_api.schema_access import (
    CalendarLinkIn,
    MeOut,
    NewTokenOut,
    TokenIn,
    TokenOut,
    TokensOut,
)
from sports_api.schemas import ErrorOut

_ATTEMPT_SECONDS = 600
_LOGINS_PER_MINUTE = 20
_TEXT = Annotated[str, Query(max_length=4096)]

access_router = APIRouter(
    responses={
        401: {"model": ErrorOut},
        403: {"model": ErrorOut},
        404: {"model": ErrorOut},
        429: {"model": ErrorOut},
    },
)


def _attempt_cookie() -> str:
    """Name the cookie of a login that has not ended."""
    return f"{cookie_name()}-login"


def _set_cookie(response: Response, name: str, value: str, seconds: int) -> None:
    """Set a cookie that no script can read and no other site sends with a change."""
    response.set_cookie(
        name,
        value,
        max_age=seconds,
        path="/",
        secure=current_settings().is_https(),
        httponly=True,
        samesite="lax",
    )


def _own_path(target: str) -> str:
    """Return a path of this app, and never the address of another site."""
    parts = urlsplit(target.replace("\\", "/"))
    is_own = not parts.scheme and not parts.netloc and target.startswith("/")
    return target if is_own and target.isprintable() else "/"


@access_router.get(
    "/api/v1/auth/login",
    status_code=302,
    response_class=RedirectResponse,
    responses={503: {"model": ErrorOut}},
)
def login(
    request: Request, target: _TEXT = "/", is_fresh: Annotated[bool, Query()] = False
) -> RedirectResponse:
    """Send the browser to the identity provider.

    Args:
        request: Incoming HTTP request.
        target: Path of the app to open afterwards.
        is_fresh: Whether to ask for the password again, also when the login is still open.

    Returns:
        A redirect.

    Raises:
        ApiError: No provider is configured, or it does not answer (503).
    """
    limit_rate(request, "login", _LOGINS_PER_MINUTE)
    settings = current_settings()
    if not settings.oidc_issuer:
        raise ApiError(503, "login_unavailable", "no identity provider is configured")
    try:
        with connect() as http:
            address, attempt = Login(settings, http).start(_own_path(target), is_fresh=is_fresh)
    except LoginFailed as exc:
        warn("login_unavailable", reason=str(exc))
        raise ApiError(503, "login_unavailable", "the identity provider does not answer") from exc
    response = RedirectResponse(address, status_code=302)
    kept = base64.urlsafe_b64encode(attempt.model_dump_json().encode()).decode()
    _set_cookie(response, _attempt_cookie(), kept, _ATTEMPT_SECONDS)
    return response


@access_router.get(
    "/api/v1/auth/start",
    status_code=302,
    response_class=RedirectResponse,
)
def start(request: Request) -> RedirectResponse:
    """Open the login at the public address of the app.

    The login page has another host name and does not know this address. It sends a person here who
    signed in there first, because a login starts and ends on the host of the app.

    Args:
        request: Incoming HTTP request.

    Returns:
        A redirect.
    """
    limit_rate(request, "login-start", _LOGINS_PER_MINUTE)
    return RedirectResponse(f"{current_settings().public_origin()}/api/v1/auth/login", 302)


@access_router.get("/api/v1/auth/callback", status_code=303, response_class=RedirectResponse)
def callback(
    request: Request, session: SessionDep, state: _TEXT = "", code: _TEXT = ""
) -> RedirectResponse:
    """Finish a login. The app shows why, when it failed.

    Args:
        request: Incoming HTTP request.
        session: Database session.
        state: State of the login.
        code: Code of the provider. Empty when the provider refused.

    Returns:
        A redirect to the app.
    """
    limit_rate(request, "login", _LOGINS_PER_MINUTE)
    try:
        kept = base64.urlsafe_b64decode(request.cookies.get(_attempt_cookie(), ""))
        attempt = Attempt.model_validate_json(kept)
        with connect() as http:
            someone = Login(current_settings(), http).finish(attempt, state, code)
    except (LoginFailed, ValueError) as exc:
        # A cookie that is missing or damaged is a ValueError too.
        warn("login_failed", reason=type(exc).__name__)
        return _back("/?login=failed")
    except NoAccess:
        return _back("/?login=no-access")
    response = _back(attempt.target)
    token = open_login(session, someone, current_time())
    _set_cookie(response, cookie_name(), token, int(SESSION_LIFETIME.total_seconds()))
    return response


def _back(target: str) -> RedirectResponse:
    """Open the app, and forget the attempt, so its state works once."""
    response = RedirectResponse(target, status_code=303)
    _set_cookie(response, _attempt_cookie(), "", 0)
    return response


@access_router.get("/api/v1/auth/me", response_model=MeOut)
def me(someone: SignedIn) -> MeOut:
    """Say who is signed in.

    Args:
        someone: The caller.

    Returns:
        The name and the role.
    """
    return MeOut(
        name=someone.name,
        is_operator=someone.is_operator,
        is_admin=someone.is_admin,
        security_url=current_settings().login_security_url,
    )


@access_router.post("/api/v1/auth/logout", status_code=204)
def logout(request: Request, session: SessionDep, _someone: Person, response: Response) -> None:
    """End the session of this browser.

    Args:
        request: Incoming HTTP request.
        session: Database session.
        _someone: The person.
        response: Outgoing HTTP response.
    """
    close_login(session, request.cookies.get(cookie_name(), ""))
    _set_cookie(response, cookie_name(), "", 0)


@access_router.get("/api/v1/calendar/links", response_model=TokensOut)
def calendar_links(session: SessionDep, someone: Person) -> TokensOut:
    """List the own calendar links.

    Args:
        session: Database session.
        someone: The person.

    Returns:
        The links, newest first.
    """
    return _page(list_tokens(session, "calendar", someone.subject))


@access_router.post(
    "/api/v1/calendar/links",
    status_code=201,
    response_model=NewTokenOut,
    responses={409: {"model": ErrorOut}},
)
def add_calendar_link(body: CalendarLinkIn, session: SessionDep, someone: Person) -> NewTokenOut:
    """Make a key that a calendar app sends as `key`. It opens the calendar files and nothing else.

    Args:
        body: Name of the link.
        session: Database session.
        someone: The person.

    Returns:
        The link, with its key for the only time.

    Raises:
        ApiError: The person has too many links (409).
    """
    if len(list_tokens(session, "calendar", someone.subject)) >= MAX_CALENDAR_LINKS:
        raise ApiError(409, "too_many_links", "delete a calendar link first")
    row, secret = issue_token(session, "calendar", body.name, someone, current_time())
    return NewTokenOut(token=_out(row), secret=secret)


@access_router.delete("/api/v1/calendar/links/{link_id}", status_code=204)
def delete_calendar_link(link_id: uuid.UUID, session: SessionDep, someone: Person) -> None:
    """Delete an own calendar link, so it stops working at once.

    Args:
        link_id: Id of the link.
        session: Database session.
        someone: The person.

    Raises:
        ApiError: The person has no such link (404).
    """
    if not revoke_token(session, link_id, someone.subject):
        raise ApiError(404, "not_found", "calendar link was not found")


@access_router.get("/api/v1/admin/tokens", dependencies=ADMINS, response_model=TokensOut)
def tokens(session: SessionDep) -> TokensOut:
    """List the tokens of all programs and the calendar links of all people.

    Args:
        session: Database session.

    Returns:
        The tokens, newest first.
    """
    return _page(list_tokens(session))


@access_router.post(
    "/api/v1/admin/tokens", dependencies=ADMINS, status_code=201, response_model=NewTokenOut
)
def add_token(body: TokenIn, session: SessionDep, someone: Person) -> NewTokenOut:
    """Make a token for a program, which sends it as `Authorization: Bearer`.

    Args:
        body: Name and role.
        session: Database session.
        someone: The admin.

    Returns:
        The token, with its text for the only time.
    """
    row, secret = issue_token(
        session, "program", body.name, someone, current_time(), is_operator=body.is_operator
    )
    return NewTokenOut(token=_out(row), secret=secret)


@access_router.delete("/api/v1/admin/tokens/{token_id}", dependencies=ADMINS, status_code=204)
def delete_token(token_id: uuid.UUID, session: SessionDep) -> None:
    """Delete any token or calendar link, so it stops working at once.

    Args:
        token_id: Id of the token.
        session: Database session.

    Raises:
        ApiError: There is no such token (404).
    """
    if not revoke_token(session, token_id):
        raise ApiError(404, "not_found", "token was not found")


def _page(rows: list[AccessToken]) -> TokensOut:
    """Describe a list of tokens."""
    return TokensOut(items=[_out(row) for row in rows])


def _out(row: AccessToken) -> TokenOut:
    """Describe a token without its text."""
    return TokenOut(
        id=row.id,
        kind=row.kind,
        name=row.name,
        is_operator=row.role == "operator",
        owner_name=row.owner_name,
        created_at=row.created_at.isoformat(),
        last_used_on=row.last_used_on.isoformat() if row.last_used_on else None,
    )
