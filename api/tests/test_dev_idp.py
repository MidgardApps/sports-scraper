"""The identity provider of the local stack signs people in like a real one."""

from collections.abc import Iterator
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest
from dev.idp import DevProvider, make_app
from fastapi.testclient import TestClient
from pydantic import SecretStr

from sports_api.config import Settings
from sports_api.oidc import Login, LoginFailed, NoAccess


@pytest.fixture(name="login")
def login_fixture() -> Iterator[Login]:
    """Return a login at the provider, without a network."""
    issuer = "http://127.0.0.1:9100"
    app = make_app(DevProvider(issuer, "sports-scraper", "local"))
    settings = Settings(oidc_issuer=issuer, oidc_client_secret=SecretStr("local"))
    with TestClient(app, base_url=issuer, follow_redirects=False) as browser:

        def answer(request: httpx.Request) -> httpx.Response:
            """Pass a request on to the app."""
            address = str(request.url)
            sent = browser.request(
                request.method, address, content=request.read(), headers=dict(request.headers)
            )
            return httpx.Response(
                sent.status_code, headers=dict(sent.headers), content=sent.content
            )

        yield Login(settings, httpx.Client(transport=httpx.MockTransport(answer)))


def _choose(login: Login, address: str, role: str) -> dict[str, str]:
    """Pick a role on the page, and return what the redirect brings back."""
    page = login.http.get(address)
    assert f'id="{role}"' in page.text
    reply = login.http.get(f"{address}&as={role}")
    assert reply.status_code == 302
    return dict(parse_qsl(urlsplit(reply.headers["location"]).query))


def test_roles_come_back_as_an_operator_a_reader_and_nobody(login: Login) -> None:
    """The three links of the page give the three outcomes."""
    for role, is_operator in (("operator", True), ("reader", False)):
        address, attempt = login.start("/")
        assert login.finish(attempt, **_choose(login, address, role)).is_operator is is_operator
    address, attempt = login.start("/")
    with pytest.raises(NoAccess):
        login.finish(attempt, **_choose(login, address, "stranger"))


def test_a_code_works_once(login: Login) -> None:
    """A second exchange of the same code fails."""
    address, attempt = login.start("/")
    back = _choose(login, address, "reader")
    login.finish(attempt, **back)
    with pytest.raises(LoginFailed):
        login.finish(attempt, **back)


def test_a_browser_goes_back_only_to_this_machine(login: Login) -> None:
    """Another address gets no code, even with a role."""
    address, _attempt = login.start("/")
    foreign = address.replace("127.0.0.1%3A5173", "example.org")
    assert foreign != address
    assert login.http.get(f"{foreign}&as=reader").status_code == 400
