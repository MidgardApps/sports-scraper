"""People sign in at the identity provider, and the browser keeps only a cookie."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from callapi import call, code_of, fields_of
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from loginkit import COOKIE, HOME, browser_of, log_in, status_of
from providerkit import Provider
from signkit import ISSUER
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.oidc import Login, LoginFailed


def test_the_browser_gets_only_a_cookie(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """No script can read it, and no other host gets it."""
    _ = session
    done = log_in(browser_of(settings), provider)
    assert (done.status_code, done.headers["location"]) == (303, "/agenda")
    cookie = next(
        text for text in done.headers.get_list("set-cookie") if text.startswith(f"{COOKIE}=")
    )
    assert {"HttpOnly", "Secure", "SameSite=lax", "Path=/"} < set(cookie.split("; "))
    assert "Domain" not in cookie
    assert provider.asked["code_challenge_method"] == "S256"


def test_a_person_signs_in_and_out(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """The session ends on the server too, so a copy of the cookie is worth nothing."""
    _ = session
    browser = browser_of(settings)
    log_in(browser, provider)
    me = fields_of(call(browser, "GET", "/api/v1/auth/me"))
    assert me == {"name": "Ana", "is_operator": False, "is_admin": False, "security_url": ""}
    reads = [status_of(browser, "GET", path) for path in ("/events", "/admin/runs")]
    assert reads == [200, 403]
    kept = browser.cookies[COOKIE]
    assert status_of(browser, "POST", "/auth/logout") == 403
    assert status_of(browser, "POST", "/auth/logout", Origin=HOME) == 204
    assert COOKIE not in browser.cookies
    assert status_of(browser, "GET", "/auth/me", Cookie=f"{COOKIE}={kept}") == 401


def test_the_groups_decide_the_role(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """The strongest group counts. Somebody whom the provider knows still needs one of the three."""
    _ = session
    paths = ("/events", "/admin/runs", "/admin/models", "/admin/tokens")
    for groups, expected in (
        (["sports-readers", "sports-operators"], [200, 200, 403, 403]),
        (["sports-operators", "sports-admins"], [200, 200, 200, 200]),
    ):
        provider.groups = groups
        browser = browser_of(settings)
        log_in(browser, provider)
        assert [status_of(browser, "GET", path) for path in paths] == expected
        me = fields_of(call(browser, "GET", "/api/v1/auth/me"))
        assert (me["is_operator"], me["is_admin"]) == (True, "sports-admins" in groups)
    provider.groups = ["friends"]
    stranger = browser_of(settings)
    assert log_in(stranger, provider).headers["location"] == "/?login=no-access"
    assert call(stranger, "GET", "/api/v1/events").status_code == 401


def test_the_login_page_finds_the_way_to_the_app(settings: Settings, session: Session) -> None:
    """The address comes from the settings, and never from the request."""
    _ = session
    browser = browser_of(settings)
    asked = {"Host": "auth.example.org", "X-Forwarded-Host": "evil.example.org"}
    reply = call(browser, "GET", "/api/v1/auth/start?target=//evil.example.org", headers=asked)
    assert (reply.status_code, reply.headers["location"]) == (302, f"{HOME}/api/v1/auth/login")
    assert "set-cookie" not in reply.headers


def test_a_session_ends_after_a_day(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """Then the provider decides again who has access."""
    _ = session
    browser = browser_of(settings)
    log_in(browser, provider)
    cookie = {"Cookie": f"{COOKIE}={browser.cookies[COOKIE]}"}
    later = browser_of(settings, datetime.now(UTC) + timedelta(hours=25))
    assert call(later, "GET", "/api/v1/auth/me", headers=cookie).status_code == 401
    # The next login deletes the row.
    log_in(later, provider)
    now = browser_of(settings)
    assert call(now, "GET", "/api/v1/auth/me", headers=cookie).status_code == 401


def test_without_a_provider_there_is_no_login(settings: Settings, session: Session) -> None:
    """Tokens still work."""
    _ = session
    plain = TestClient(create_app(settings), follow_redirects=False)
    assert code_of(call(plain, "GET", "/api/v1/auth/login")) == "login_unavailable"


def test_calls_to_the_provider_can_stay_inside_the_network(settings: Settings) -> None:
    """The internal address gets the calls, and the headers of a proxy name the public one."""
    seen: list[tuple[str, str, str]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        """Note the call, and give no document."""
        named = request.headers["x-forwarded-host"]
        seen.append((str(request.url), request.headers["x-forwarded-proto"], named))
        return httpx.Response(500)

    inside = settings.model_copy(
        update={"oidc_issuer": ISSUER, "oidc_internal_url": "http://provider:9091/"}
    )
    with (
        httpx.Client(transport=httpx.MockTransport(answer)) as http,
        pytest.raises(LoginFailed, match="status 500"),
    ):
        Login(inside, http).start("/")
    address = "http://provider:9091/.well-known/openid-configuration"
    assert seen == [(address, "https", "auth.example.org")]
