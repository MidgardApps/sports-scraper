"""Who may call an endpoint. Only the login and the health need no person and no token."""

from ipaddress import IPv6Address, IPv6Network, ip_address
from typing import Annotated

from fastapi import Depends, Query, Request
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from sports_api.access import Identity, TokenKind, person_of, token_identity
from sports_api.logging import get_logger
from sports_api.present import ApiError
from sports_api.ratelimit import allow_request, is_limited
from sports_api.runtime import current_settings, current_time, open_session

SessionDep = Annotated[Session, Depends(open_session)]
# A browser keeps a cookie of this name only from this exact host, and only over HTTPS.
SECURE_COOKIE = "__Host-sports"
PLAIN_COOKIE = "sports"
# Wrong tokens per minute and client before the client is refused for the rest of the minute.
REFUSED_PER_MINUTE = 10
# One internet connection gets a whole IPv6 network of this size, so its addresses count together.
_IPV6_PREFIX = 64
_SAFE = frozenset({"GET", "HEAD", "OPTIONS"})

_cookie = APIKeyCookie(name=SECURE_COOKIE, auto_error=False, description="A signed-in browser")
_bearer = HTTPBearer(auto_error=False, description="The token of a program")
Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def cookie_name() -> str:
    """Return the name of the session cookie. Without HTTPS a browser refuses the secure one.

    Returns:
        The name.
    """
    return SECURE_COOKIE if current_settings().is_https() else PLAIN_COOKIE


def caller(
    request: Request,
    session: SessionDep,
    bearer: Bearer,
    _documented: Annotated[str | None, Depends(_cookie)] = None,
) -> Identity | None:
    """Find who calls. It runs as a dependency, before the body is validated.

    Args:
        request: Incoming HTTP request.
        session: Database session.
        bearer: Token of a program.
        _documented: The cookie, for the API document only.

    Returns:
        The caller, or None without a session and without a token.
    """
    if bearer is not None:
        return _token(request, session, "program", bearer.credentials)
    cookie = request.cookies.get(cookie_name(), "")
    someone = person_of(session, cookie, current_time()) if cookie else None
    if someone is not None:
        _require_own_page(request)
    return someone


Caller = Annotated[Identity | None, Depends(caller)]


def signed_in(found: Caller) -> Identity:
    """Let a person or a program through.

    Args:
        found: The caller.

    Returns:
        The caller.

    Raises:
        ApiError: Nobody is signed in (401).
    """
    if found is None:
        raise ApiError(401, "unauthorized", "sign in, or send a token")
    return found


SignedIn = Annotated[Identity, Depends(signed_in)]


def operator(found: SignedIn) -> Identity:
    """Let only an operator through.

    Args:
        found: The caller.

    Returns:
        The caller.

    Raises:
        ApiError: The caller only reads (403).
    """
    if not found.is_operator:
        raise ApiError(403, "forbidden", "only an operator may do this")
    return found


def admin(found: SignedIn) -> Identity:
    """Let only an admin through.

    Args:
        found: The caller.

    Returns:
        The caller.

    Raises:
        ApiError: The caller has another role (403).
    """
    if not found.is_admin:
        raise ApiError(403, "forbidden", "only an admin may do this")
    return found


def person(found: SignedIn) -> Identity:
    """Let only a person through, so a token cannot make another one that outlives it.

    Args:
        found: The caller.

    Returns:
        The person.

    Raises:
        ApiError: The caller is a program (403).
    """
    if not found.subject:
        raise ApiError(403, "person_needed", "sign in with a browser for this")
    return found


Person = Annotated[Identity, Depends(person)]


def program(found: SignedIn) -> Identity:
    """Let only a program through.

    Args:
        found: The caller.

    Returns:
        The program.

    Raises:
        ApiError: The caller is a person (403).
    """
    if found.subject:
        raise ApiError(403, "program_needed", "only a program with a token may do this")
    return found


def calendar_reader(
    request: Request,
    session: SessionDep,
    found: Caller,
    key: Annotated[str, Query(max_length=100, description="Key of a calendar link")] = "",
) -> Identity:
    """Let the key of a calendar link through too. A calendar app cannot send a header.

    Args:
        request: Incoming HTTP request.
        session: Database session.
        found: The caller, when there is one.
        key: Key of a calendar link.

    Returns:
        The caller.
    """
    return signed_in(_token(request, session, "calendar", key) if key else found)


READERS = [Depends(signed_in)]
CALENDARS = [Depends(calendar_reader)]
GUARDED = [Depends(operator)]
ADMINS = [Depends(admin)]


def _token(request: Request, session: Session, kind: TokenKind, token: str) -> Identity:
    """Check a token. Only a refused one counts against the limit of a client.

    A program that works fast is not locked out, and a client that guesses tokens is.
    """
    host = _client_host(request)
    if is_limited("token_refused", host, REFUSED_PER_MINUTE):
        raise _too_many("token_refused", host)
    found = token_identity(session, kind, token, current_time())
    if found is None:
        allow_request("token_refused", host, REFUSED_PER_MINUTE)
        get_logger().warning("token_refused", kind=kind)
        raise ApiError(401, "unauthorized", "the token was rejected")
    return found


def _require_own_page(request: Request) -> None:
    """Refuse a change that another site sends with the cookie of a person.

    A browser writes the Origin of every such request, and a page cannot change it.
    """
    if request.method in _SAFE:
        return
    if request.headers.get("origin") != current_settings().public_origin():
        raise ApiError(403, "cross_site", "this request did not come from the app")


def _client_host(request: Request) -> str:
    """Return the caller of a request, as the limits count it."""
    return one_caller(request.client.host) if request.client is not None else "unknown"


def one_caller(address: str) -> str:
    """Return what the limits count as one caller.

    Args:
        address: Address of a client.

    Returns:
        An IPv4 address, or the /64 network of an IPv6 address. Other text stays as it is.
    """
    try:
        found = ip_address(address)
    except ValueError:
        return address
    if not isinstance(found, IPv6Address):
        return address
    if found.ipv4_mapped is not None:
        return str(found.ipv4_mapped)
    return str(IPv6Network((int(found), _IPV6_PREFIX), strict=False))


def _too_many(bucket: str, host: str) -> ApiError:
    """Build the refusal of a limit, and log its name once a minute for each client.

    The line never holds the address. scripts/watch-refusals.sh counts these lines.
    """
    if allow_request(f"logged:{bucket}", host, 1):
        get_logger().warning("requests_blocked", kind=bucket)
    return ApiError(429, "rate_limited", "too many requests")


def limit_rate(request: Request, bucket: str, limit: int) -> None:
    """Enforce the sliding-window rate limit of one client.

    Args:
        request: Incoming HTTP request.
        bucket: Endpoint group.
        limit: Requests per minute.

    Raises:
        ApiError: The client sent too many requests.
    """
    host = _client_host(request)
    if not allow_request(bucket, host, limit):
        raise _too_many(bucket, host)
