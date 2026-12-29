"""Invitations that nobody can send, or that come twice."""

import json
from datetime import UTC, datetime

import httpx
import pytest
from callapi import code_of
from sqlalchemy.orm import Session

from peoplekit import GOOD, OLD, START, Club
from sports_api.access import Identity
from sports_api.accounts import Accounts, Invitation
from sports_api.models import AccountLink
from sports_api.people import People
from sports_api.people_file import Person
from sports_api.people_mail import Mail
from sports_api.present import ApiError


def test_nobody_is_invited_twice(club: Club) -> None:
    """A name and an address belong to one person, in any case of the letters."""
    club.invite()
    person = {"name": "Outra", "role": "reader"}
    for username, email, code in (
        ("rui", "new@example.org", "person_exists"),
        ("novo", "RUI@example.org", "address_in_use"),
        ("vitor", "new@example.org", "invitation_open"),
        ("novo", "Vitor@Example.org", "invitation_open"),
    ):
        reply = club.ask("POST", "/invitations", username=username, email=email, **person)
        assert (reply.status_code, code_of(reply)) == (409, code), (username, email)


def test_a_name_that_was_taken_meanwhile_is_refused(club: Club) -> None:
    """An operator of the server can add the same name with scripts/login-user.sh."""
    club.invite("eva")
    club.invite("vitor")
    token = club.last_token()
    users = START["users"] | {"vitor": START["users"]["rui"]}
    club.file.write_text(json.dumps({"users": users}), encoding="utf-8")
    reply = club.open_link("accept", token=token, password=GOOD)
    assert (reply.status_code, code_of(reply)) == (409, "person_exists")
    assert club.users()["vitor"]["password"] == OLD


@pytest.mark.parametrize(
    "wrong",
    [
        {"username": "Rui"},
        {"username": ".."},
        {"username": "a/b"},
        {"name": "Ana\r\nBcc: all@example.org"},
        {"name": " "},
        {"email": "a@b"},
        {"email": "a@example.org\nBcc: b@example.org"},
        {"email": "a@example.org, b@example.org"},
        {"role": "owner"},
        {"password": "chosen by the admin"},
    ],
)
def test_an_invitation_with_odd_values_is_refused(club: Club, wrong: dict[str, str]) -> None:
    """Nothing can add a line to a mail, and an admin cannot set a password."""
    fine = {"username": "vitor", "name": "Vitor", "email": "v@example.org", "role": "reader"}
    assert club.ask("POST", "/invitations", **(fine | wrong)).status_code == 422
    assert club.mails == []


def test_two_admins_at_the_same_moment_send_one_invitation(session: Session) -> None:
    """The second one is refused by the database, because both saw no invitation."""
    now = datetime.now(UTC)
    sent: list[str] = []

    class Quiet(People):
        """A service that takes every mail."""

        def everybody(self) -> list[Person]:
            """Nobody has an account."""
            return []

        def mail(self, mail: Mail) -> None:
            """Remember whom the mail is for."""
            sent.append(mail.username)

    class Late(Accounts):
        """An admin who looked before the other one was ready."""

        def invitations(self) -> list[AccountLink]:
            """See nothing."""
            return []

    new = Invitation("vitor", "Vitor", "v@example.org", "reader")
    people = Quiet(httpx.Client())
    Accounts(session, people, now).invite(new, Identity("Ana", "admin", "s"))
    with pytest.raises(ApiError, match="same moment"):
        Late(session, people, now).invite(new, Identity("Rui", "admin", "t"))
    assert sent == ["vitor"]
