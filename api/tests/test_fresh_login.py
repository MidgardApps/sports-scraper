"""A login that asks for the password again, and the page of the second factor."""

from datetime import UTC, datetime

import pytest
from callapi import call
from sqlalchemy import select
from sqlalchemy.orm import Session

from loginkit import browser_of, log_in
from providerkit import Provider
from sports_api.config import Settings
from sports_api.models import LoginSession
from sports_api.schema_access import MeOut

# The person whom the provider of the tests signs in.
_ROWS = select(LoginSession).where(LoginSession.subject == "person-1")


@pytest.mark.parametrize("has_time", [True, False])
def test_a_fresh_login_asks_for_the_password(
    settings: Settings, session: Session, provider: Provider, has_time: bool
) -> None:
    """The provider says when the password was given, and an ordinary login does not ask for it."""
    moment = int(datetime.now(UTC).timestamp()) - 60
    provider.claims = {"auth_time": moment} if has_time else {}
    browser = browser_of(settings)
    log_in(browser, provider)
    assert "prompt" not in provider.asked
    log_in(browser, provider, "/admin", is_fresh="true")
    assert provider.asked["prompt"] == "login"
    times = {row.signed_in_at for row in session.scalars(_ROWS)}
    assert times == {datetime.fromtimestamp(moment, UTC) if has_time else None}


def test_the_app_knows_the_page_of_the_second_factor(
    settings: Settings, session: Session, provider: Provider
) -> None:
    """The account links to it. Without a page of the login server, there is no link."""
    _ = session
    page = "https://auth.example.org/seguranca"
    for address in (page, ""):
        browser = browser_of(settings.model_copy(update={"login_security_url": address}))
        log_in(browser, provider)
        me = MeOut.model_validate_json(call(browser, "GET", "/api/v1/auth/me").text)
        assert me.security_url == address
