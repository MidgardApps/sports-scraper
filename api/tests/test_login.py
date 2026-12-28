"""People sign in at the identity provider, and the browser keeps only a cookie."""

from datetime import UTC, datetime, timedelta

import httpx
import httpx2
import pytest
from callapi import call, code_of, fields_of
from cryptography.hazmat.primitives.asymmetric import ec
from pydantic import SecretStr
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from providerkit import CLIENT, ISSUER, PROOF, Provider
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.db import make_engine, make_session_factory
from sports_api.oidc import Login, LoginFailed

_HOME = "https://races.example.org"
_COOKIE = "__Host-sports"


@pytest.fixture(name="provider")
def _provider(monkeypatch: pytest.MonkeyPatch) -> Provider:
    """The provider that the routes reach."""
    found = Provider()
    monkeypatch.setattr("sports_api.routes_access.connect", found.client)
    return found


def _browser(settings: Settings, moment: datetime | None = None) -> TestClient:
    """Return a browser of a server with HTTPS and a login."""
    ready = settings.model_copy(
        update={
            "public_url": _HOME,
            "oidc_issuer": ISSUER,
            "oidc_client_id": CLIENT,
            "oidc_client_secret": SecretStr(PROOF),
        }
    )
    factory = make_session_factory(make_engine(ready))
    app = create_app(ready, factory, clock=(lambda: moment) if moment else None)
    return TestClient(app, base_url=_HOME, follow_redirects=False)


def _log_in(browser: TestClient, provider: Provider, target: str = "/agenda") -> httpx2.Response:
    """Go to the provider and come back."""
    started = call(browser, "GET", "/api/v1/auth/login", params={"target": target})
    assert started.status_code == 302
    back = provider.sign_in(started.headers["location"])
    return call(browser, "GET", "/api/v1/auth/callback", params=back)


def _status(browser: TestClient, method: str, path: str, **headers: str) -> int:
    """Call a route and return the status."""
    return call(browser, method, f"/api/v1{path}", headers=headers).status_code


def test_the_browser_gets_only_a_cookie(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """No script can read it, and no other host gets it."""
    _ = session
    done = _log_in(_browser(settings), provider)
    assert (done.status_code, done.headers["location"]) == (303, "/agenda")
    cookie = next(
        text for text in done.headers.get_list("set-cookie") if text.startswith(f"{_COOKIE}=")
    )
    assert {"HttpOnly", "Secure", "SameSite=lax", "Path=/"} < set(cookie.split("; "))
    assert "Domain" not in cookie
    assert provider.asked["code_challenge_method"] == "S256"


def test_a_person_signs_in_and_out(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """The session ends on the server too, so a copy of the cookie is worth nothing."""
    _ = session
    browser = _browser(settings)
    _log_in(browser, provider)
    me = fields_of(call(browser, "GET", "/api/v1/auth/me"))
    assert me == {"name": "Ana", "is_operator": False}
    reads = [_status(browser, "GET", path) for path in ("/events", "/admin/runs")]
    assert reads == [200, 403]
    kept = browser.cookies[_COOKIE]
    assert _status(browser, "POST", "/auth/logout") == 403
    assert _status(browser, "POST", "/auth/logout", Origin=_HOME) == 204
    assert _COOKIE not in browser.cookies
    assert _status(browser, "GET", "/auth/me", Cookie=f"{_COOKIE}={kept}") == 401


def test_the_groups_decide_the_role(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """Somebody whom the provider knows still needs one of the two groups."""
    _ = session
    provider.groups = ["sports-operators"]
    browser = _browser(settings)
    _log_in(browser, provider)
    assert call(browser, "GET", "/api/v1/admin/runs").status_code == 200
    provider.groups = ["friends"]
    stranger = _browser(settings)
    assert _log_in(stranger, provider).headers["location"] == "/?login=no-access"
    assert call(stranger, "GET", "/api/v1/events").status_code == 401


def test_a_session_ends_after_a_day(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """Then the provider decides again who has access."""
    _ = session
    browser = _browser(settings)
    _log_in(browser, provider)
    cookie = {"Cookie": f"{_COOKIE}={browser.cookies[_COOKIE]}"}
    later = _browser(settings, datetime.now(UTC) + timedelta(hours=25))
    assert call(later, "GET", "/api/v1/auth/me", headers=cookie).status_code == 401
    # The next login deletes the row.
    _log_in(later, provider)
    now = _browser(settings)
    assert call(now, "GET", "/api/v1/auth/me", headers=cookie).status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"nonce": "of another browser"},
        {"aud": "another-client"},
        {"iss": "https://evil.example.org"},
        {"exp": 1},
    ],
)
def test_a_wrong_id_token_is_refused(
    settings: Settings, session: Session, provider: Provider, claims: dict[str, str | int]
) -> None:
    """Nobody is signed in, and the app says that the login failed."""
    _ = session
    provider.claims = claims
    browser = _browser(settings)
    assert _log_in(browser, provider).headers["location"] == "/?login=failed"
    assert _COOKIE not in browser.cookies


def test_other_signs_of_a_forged_login(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """Another key, another person, another state, another issuer, or a provider that is down."""
    _ = session
    provider.signs_with = ec.generate_private_key(ec.SECP256R1())
    assert _log_in(_browser(settings), provider).headers["location"] == "/?login=failed"
    provider.signs_with = None
    provider.info = {"sub": "person-2"}
    assert _log_in(_browser(settings), provider).headers["location"] == "/?login=failed"
    provider.info = {}
    browser = _browser(settings)
    started = call(browser, "GET", "/api/v1/auth/login")
    provider.sign_in(started.headers["location"])
    other = {"state": "of-another-browser", "code": "one-code"}
    for params in (other, {}):
        reply = call(browser, "GET", "/api/v1/auth/callback", params=params)
        assert reply.headers["location"] == "/?login=failed"
    provider.issuer = "https://evil.example.org"
    assert code_of(call(browser, "GET", "/api/v1/auth/login")) == "login_unavailable"
    provider.works = False
    assert call(browser, "GET", "/api/v1/auth/login").status_code == 503


@pytest.mark.parametrize(
    "target", ["https://evil.example.org/", "//evil.example.org", "/\\evil.example.org", "agenda"]
)
def test_the_login_only_leads_back_to_the_app(
    settings: Settings, session: Session, provider: Provider, target: str
) -> None:
    """A link to the login cannot send anybody to another site."""
    _ = session
    assert _log_in(_browser(settings), provider, target).headers["location"] == "/"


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
