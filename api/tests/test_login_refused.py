"""A login that somebody forged signs nobody in."""

import pytest
from callapi import call, code_of
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy.orm import Session

from loginkit import COOKIE, browser_of, log_in
from providerkit import Provider
from sports_api.config import Settings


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
    browser = browser_of(settings)
    assert log_in(browser, provider).headers["location"] == "/?login=failed"
    assert COOKIE not in browser.cookies


def test_other_signs_of_a_forged_login(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """Another key, another person, another state, another issuer, or a provider that is down."""
    _ = session
    provider.signs_with = ec.generate_private_key(ec.SECP256R1())
    assert log_in(browser_of(settings), provider).headers["location"] == "/?login=failed"
    provider.signs_with = None
    provider.info = {"sub": "person-2"}
    assert log_in(browser_of(settings), provider).headers["location"] == "/?login=failed"
    provider.info = {}
    browser = browser_of(settings)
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
    assert log_in(browser_of(settings), provider, target).headers["location"] == "/"
