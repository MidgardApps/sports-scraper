"""An admin removes the second factor of somebody who lost the phone."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from callapi import call, code_of
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import cookies_of
from loginkit import browser_of, log_in
from peoplekit import Club, helper, know, service, text_of
from providerkit import Provider
from sports_api.config import Settings
from sports_api.models import LoginSession
from sports_api.people_factor import FactorResets, NoAnswer
from sports_api.schema_access import MeOut
from sports_api.schema_people import FactorResetOut

_ROUTE = "/people/rui/factor-reset"
# The person whom the provider of the tests signs in.
_ROWS = select(LoginSession).where(LoginSession.subject == "person-1")


def _is_told(text: str) -> bool:
    """Say whether the answer promises a mail to the person."""
    return FactorResetOut.model_validate_json(text).is_told


@pytest.fixture(name="fresh")
def _fresh(club: Club) -> Club:
    """An admin who gave the password a moment ago."""
    row = club.session.scalars(select(LoginSession).where(LoginSession.name == "Ana")).one()
    row.signed_in_at = datetime.now(UTC)
    club.session.commit()
    return club


def test_the_person_signs_in_again_and_gets_a_mail(fresh: Club) -> None:
    """The open session ends, and the mail names the page for a new factor."""
    know(fresh.session, "rui", "Rui")
    rui = TestClient(fresh.admin.app)
    rui.cookies.update(cookies_of(fresh.session, "Rui", "operator"))
    reply = fresh.ask("POST", _ROUTE)
    assert reply.status_code == 200
    assert _is_told(reply.text)
    assert fresh.resets == ["rui"]
    assert call(rui, "GET", "/api/v1/auth/me").status_code == 401
    assert "To: Rui <rui@example.org>" in fresh.mails[-1].as_string()
    assert "https://auth.example.org/seguranca" in text_of(fresh.mails[-1])


def test_a_session_from_long_ago_removes_nothing(fresh: Club) -> None:
    """So a stolen session of an admin cannot take the protection of the others away."""
    row = fresh.session.scalars(select(LoginSession).where(LoginSession.name == "Ana")).one()
    for moment in (None, datetime.now(UTC) - timedelta(minutes=11)):
        row.signed_in_at = moment
        fresh.session.commit()
        assert fresh.refusal("POST", _ROUTE) == (403, "login_too_old")
    assert (fresh.resets, fresh.mails) == ([], [])


def test_the_own_factor_and_an_unknown_person_are_refused(fresh: Club) -> None:
    """An admin changes the own factor on the page of the login."""
    assert fresh.refusal("POST", "/people/chefe/factor-reset") == (409, "own_account")
    assert fresh.refusal("POST", "/people/vitor/factor-reset") == (404, "no_person")
    assert fresh.resets == []


def test_a_factor_that_stays_is_said(fresh: Club) -> None:
    """Nobody is told by mail about something that did not happen."""
    fresh.helper_says = "failed"
    assert fresh.refusal("POST", _ROUTE) == (503, "factor_not_reset")
    assert fresh.mails == []
    # The account itself goes in any case.
    assert fresh.ask("DELETE", "/people/rui").status_code == 204
    assert "rui" not in fresh.users()


def test_a_removed_person_leaves_no_factor(club: Club) -> None:
    """The next person with this short name would need the phone of the one before."""
    assert club.ask("DELETE", "/people/rui").status_code == 204
    assert club.resets == ["rui"]


def test_a_mail_that_does_not_leave_is_said(fresh: Club) -> None:
    """The admin then tells the person."""
    fresh.mail_works = False
    assert not _is_told(fresh.ask("POST", _ROUTE).text)


def test_the_helper_answers_through_the_folder(people_list: Path) -> None:
    """Only a known person is asked for, and nothing stays in the folder."""
    folder = people_list.parent
    (folder / "rui.done").write_text("failed", encoding="utf-8")
    with service(people_list) as client, helper(folder, "done\n") as asked:
        assert call(client, "POST", _ROUTE).status_code == 204
        unknown = call(client, "POST", "/people/vitor/factor-reset")
        assert (unknown.status_code, code_of(unknown)) == (404, "no_person")
    assert asked == ["rui"]
    assert [one.name for one in folder.iterdir()] == ["users.json"]


def test_a_helper_that_fails_or_is_away(tmp_path: Path) -> None:
    """A question that stays would remove a later factor."""
    resets = FactorResets(tmp_path, patience=0.2)
    with helper(tmp_path, "failed"), pytest.raises(NoAnswer):
        resets.reset("rui")
    for name in ("rui", "../rui", "-rui", ""):
        with pytest.raises(NoAnswer):
            resets.reset(name)
    assert list(tmp_path.iterdir()) == []
    with pytest.raises(NoAnswer):
        FactorResets(tmp_path / "gone").reset("rui")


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
