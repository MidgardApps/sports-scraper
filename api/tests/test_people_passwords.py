"""A person chooses a password behind a link, and an admin never sees one."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from accesskit import cookies_of
from peoplekit import GOOD, OLD, Club, know, text_of
from sports_api.access import person_of
from sports_api.guard import PLAIN_COOKIE
from sports_api.models import AccountLink


def test_an_admin_never_sees_the_link(club: Club) -> None:
    """The old password works until the person chooses another one, within an hour."""
    know(club.session, "rui", "Rui")
    reply = club.ask("POST", "/people/rui/password-link", is_locked=False)
    token = club.last_token()
    assert token not in reply.text
    assert '"is_sent":true' in reply.text
    assert club.users()["rui"]["password"] == OLD
    assert '"kind":"password"' in club.open_link("preview", token=token).text
    row = club.session.scalars(select(AccountLink)).one()
    assert row.expires_at - row.created_at == timedelta(hours=1)
    assert club.invitations() == [], "it is not an invitation"


def test_a_person_chooses_a_new_password(club: Club) -> None:
    """It ends the open sessions, and the person is told about the change."""
    know(club.session, "rui", "Rui")
    cookie = cookies_of(club.session, "Rui", "operator")
    club.ask("POST", "/people/rui/password-link", is_locked=False)
    token = club.last_token()
    assert club.open_link("accept", token=token, password=GOOD).status_code == 204
    assert club.users()["rui"]["password"] != OLD
    assert "foi alterada" in text_of(club.mails[-1])
    club.session.expire_all()
    assert person_of(club.session, cookie[PLAIN_COOKIE], datetime.now(UTC)) is None
    assert club.open_link("accept", token=token, password=GOOD).status_code == 404


def test_a_stolen_password_stops_at_once(club: Club) -> None:
    """The account opens again only with the link in the mail."""
    know(club.session, "rui", "Rui")
    cookies_of(club.session, "Rui", "operator")
    club.ask("POST", "/people/rui/password-link", is_locked=True)
    assert club.people()["rui"].is_locked
    assert club.users()["rui"]["disabled"] is True and club.users()["rui"]["password"] != OLD
    club.open_link("accept", token=club.last_token(), password=GOOD)
    assert not club.people()["rui"].is_locked


def test_somebody_who_never_came_has_more_time(club: Club) -> None:
    """A second link ends the first, and the change counts without its mail."""
    club.ask("POST", "/people/rui/password-link", is_locked=False)
    first = club.last_token()
    club.ask("POST", "/people/rui/password-link", is_locked=False)
    row = club.session.scalars(select(AccountLink)).one()
    assert row.expires_at - row.created_at == timedelta(days=14)
    assert club.open_link("preview", token=first).status_code == 404
    club.mail_works = False
    assert club.open_link("accept", token=club.last_token(), password=GOOD).status_code == 204
    failed = club.ask("POST", "/people/rui/password-link", is_locked=False)
    assert '"is_sent":false' in failed.text
    assert club.refusal("POST", "/people/nobody/password-link", is_locked=False) == (
        404,
        "no_person",
    )
