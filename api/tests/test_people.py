"""An admin manages who has access."""

import json
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from callapi import call, code_of
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import cookies_of, made_token
from peoplekit import GOOD, OLD, START, Club, club_of, know, text_of
from sports_api.access import Identity, open_login, person_of
from sports_api.account_prune import prune_links
from sports_api.accounts import Accounts, Invitation
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.guard import PLAIN_COOKIE
from sports_api.models import AccountLink, KnownPerson
from sports_api.people import People
from sports_api.people_file import Person
from sports_api.people_mail import Mail
from sports_api.present import ApiError


@pytest.fixture(name="club")
def _club(
    settings: Settings, session: Session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Club]:
    """An admin called Ana and an operator called Rui."""
    with club_of(settings, session, tmp_path, monkeypatch) as club:
        yield club


def _refusal(club: Club, method: str, path: str, **body: str | bool) -> tuple[int, str]:
    """Return why a call was refused."""
    reply = club.ask(method, path, **body)
    return reply.status_code, code_of(reply)


def test_the_list_says_who_has_which_role_and_no_hash(club: Club) -> None:
    """The last sign-in is there once there was one."""
    found = club.people()
    assert [(one.name, one.role, one.is_you) for one in found.values()] == [
        ("Ana", "admin", True),
        ("Rui", "operator", False),
    ]
    assert found["chefe"].last_login_on == "2026-12-01"
    assert found["rui"].last_login_on is None
    assert "h2" not in club.ask("GET", "/people").text


def test_a_new_role_counts_at_once(club: Club) -> None:
    """The open session ends, and what this app does not know stays in the file."""
    know(club.session, "rui", "Rui")
    cookie = cookies_of(club.session, "Rui", "operator")
    reply = club.ask("PUT", "/people/rui/role", role="admin")
    assert reply.status_code == 200 and club.people()["rui"].role == "admin"
    club.session.expire_all()
    assert person_of(club.session, cookie[PLAIN_COOKIE], datetime.now(UTC)) is None
    stored = club.users()["rui"]
    assert stored["groups"] == ["other-app", "sports-admins"]
    assert (stored["password"], stored["extra"]) == (OLD, {"kept": True})


def test_a_removed_person_loses_the_session_and_the_calendars(club: Club) -> None:
    """The keys of programs stay, because others use them."""
    know(club.session, "rui", "Rui")
    rui = TestClient(club.admin.app)
    rui.cookies.update(cookies_of(club.session, "Rui", "operator"))
    key = made_token(rui, "/api/v1/calendar/links", "telefone").secret
    calendar = f"/api/v1/calendar/enrollments.ics?key={key}"
    assert call(club.stranger, "GET", calendar).status_code == 200
    club.ask("POST", "/people/rui/password-link", is_locked=False)
    assert club.ask("DELETE", "/people/rui").status_code == 204
    assert "rui" not in club.users()
    assert call(rui, "GET", "/api/v1/auth/me").status_code == 401
    assert call(club.stranger, "GET", calendar).status_code == 401
    assert club.open_link("preview", token=club.last_token()).status_code == 404
    assert _refusal(club, "DELETE", "/people/rui") == (404, "no_person")


def test_nobody_changes_the_own_access(club: Club) -> None:
    """An admin cannot lock the door from outside by mistake."""
    for method, path, body in (
        ("PUT", "/people/chefe/role", {"role": "reader"}),
        ("DELETE", "/people/chefe", {}),
        ("POST", "/people/chefe/password-link", {"is_locked": True}),
    ):
        assert _refusal(club, method, path, **body) == (409, "own_account")
    assert club.users()["chefe"]["groups"] == ["sports-admins"]


def test_one_admin_always_stays(club: Club) -> None:
    """An admin whom the list does not know by name still cannot remove the last one."""
    club.session.query(KnownPerson).delete()
    club.session.commit()
    for method, path, body in (
        ("PUT", "/people/chefe/role", {"role": "operator"}),
        ("DELETE", "/people/chefe", {}),
        ("POST", "/people/chefe/password-link", {"is_locked": True}),
    ):
        assert _refusal(club, method, path, **body) == (409, "last_admin")
    club.ask("PUT", "/people/rui/role", role="admin")
    assert club.ask("DELETE", "/people/chefe").status_code == 204


def test_an_invitation_becomes_an_account(club: Club) -> None:
    """The password is chosen by the person, and the address leaves the database."""
    made = club.invite("vitor", "operator")
    assert (made.state, made.role, made.invited_by) == ("sent", "operator", "Ana")
    assert "vitor" not in club.users()
    mail = club.mails[-1]
    assert mail["To"] == "Pessoa vitor <vitor@example.org>"
    assert "aplicação de autenticação" in text_of(mail)
    token = club.last_token()
    link = club.open_link("preview", token=token)
    assert link.status_code == 200 and '"needs_second_factor":true' in link.text
    assert "vitor@example.org" not in link.text
    assert club.open_link("accept", token=token, password=GOOD).status_code == 204
    entry = club.users()["vitor"]
    assert str(entry["password"]).startswith("$argon2id$v=19$m=19456,t=2,p=1$")
    assert (entry["groups"], entry["email"]) == (["sports-operators"], "vitor@example.org")
    done = club.invitations()[0]
    assert (done.state, done.email) == ("accepted", "") and done.accepted_at
    for action in ("preview", "accept"):
        body = {"token": token} | ({"password": GOOD} if action == "accept" else {})
        reply = club.open_link(action, **body)
        assert (reply.status_code, code_of(reply)) == (404, "link_invalid")
    assert _refusal(club, "DELETE", f"/invitations/{made.id}") == (404, "not_found")


def test_a_weak_password_leaves_the_link_open(club: Club) -> None:
    """The words of the person are the first that somebody would try."""
    club.invite()
    token = club.last_token()
    for weak in ("passwordpassword", "pessoa vitor", "vitor@example.org", "abcabcabcabcabc"):
        reply = club.open_link("accept", token=token, password=weak)
        assert (reply.status_code, code_of(reply)) == (422, "easy_to_guess"), weak
    short = "x7$kQ!"
    reply = club.open_link("accept", token=token, password=short)
    assert reply.status_code == 422 and short not in reply.text
    assert club.open_link("accept", token=token, password="ç" * 129).status_code == 422
    assert club.open_link("accept", token=token, password=GOOD).status_code == 204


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


def test_a_new_mail_ends_the_link_of_the_old_one(club: Club) -> None:
    """The same is true for an invitation that was cancelled."""
    made = club.invite()
    first = club.last_token()
    again = club.ask("POST", f"/invitations/{made.id}/send")
    assert again.status_code == 200
    second = club.last_token()
    assert first != second
    assert club.open_link("preview", token=first).status_code == 404
    assert club.open_link("preview", token=second).status_code == 200
    assert club.ask("DELETE", f"/invitations/{made.id}").status_code == 204
    assert club.open_link("accept", token=second, password=GOOD).status_code == 404
    assert club.invitations() == [] and "vitor" not in club.users()


def test_a_mail_that_fails_is_seen_and_sent_again(club: Club) -> None:
    """The invitation stays, so nobody types it twice."""
    club.mail_works = False
    made = club.invite()
    assert made.state == "failed"
    club.mail_works = True
    club.ask("POST", f"/invitations/{made.id}/send")
    assert [row.state for row in club.invitations()] == ["sent"]


def _age(club: Club, days: int) -> None:
    """Make every link older."""
    for row in club.session.scalars(select(AccountLink)):
        row.expires_at -= timedelta(days=days)
    club.session.commit()


def test_an_invitation_expires(club: Club) -> None:
    """It can be sent again, or replaced by a new one for the same name."""
    made = club.invite()
    token = club.last_token()
    assert 13 < (datetime.fromisoformat(made.expires_at) - datetime.now(UTC)).days + 1 <= 14
    _age(club, 15)
    assert club.invitations()[0].state == "expired"
    assert club.open_link("accept", token=token, password=GOOD).status_code == 404
    assert club.ask("POST", f"/invitations/{made.id}/send").status_code == 200
    assert club.invitations()[0].state == "sent"
    _age(club, 15)
    club.invite()
    assert [row.state for row in club.invitations()] == ["sent"]


def test_a_person_chooses_a_new_password(club: Club) -> None:
    """The admin never sees the link, and the person is told about the change."""
    know(club.session, "rui", "Rui")
    cookie = cookies_of(club.session, "Rui", "operator")
    reply = club.ask("POST", "/people/rui/password-link", is_locked=False)
    token = club.last_token()
    assert reply.status_code == 200 and token not in reply.text and '"is_sent":true' in reply.text
    assert club.users()["rui"]["password"] == OLD, "the old one works until then"
    assert call(club.stranger, "GET", "/api/v1/auth/me").status_code == 401
    assert '"kind":"password"' in club.open_link("preview", token=token).text
    row = club.session.scalars(select(AccountLink)).one()
    assert row.expires_at - row.created_at == timedelta(hours=1)
    assert club.open_link("accept", token=token, password=GOOD).status_code == 204
    assert club.users()["rui"]["password"] != OLD
    assert "foi alterada" in text_of(club.mails[-1])
    club.session.expire_all()
    assert person_of(club.session, cookie[PLAIN_COOKIE], datetime.now(UTC)) is None
    assert club.open_link("accept", token=token, password=GOOD).status_code == 404
    assert club.invitations() == [], "it is not an invitation"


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
    assert _refusal(club, "POST", "/people/nobody/password-link", is_locked=False) == (
        404,
        "no_person",
    )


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


def test_a_guess_is_slowed_down(club: Club) -> None:
    """Ten tries a minute, and a token has 256 bits."""
    answers = [club.open_link("preview", token=f"guess-{n}").status_code for n in range(12)]
    assert answers == [404] * 10 + [429] * 2


def test_the_list_that_does_not_answer_changes_nothing(club: Club) -> None:
    """The page says so, and the link still works later."""
    club.invite()
    token = club.last_token()
    club.service_works = False
    assert _refusal(club, "GET", "/people") == (503, "people_unavailable")
    assert club.open_link("accept", token=token, password=GOOD).status_code == 503
    club.service_works = True
    club.file.write_text("users: [", encoding="utf-8")
    assert _refusal(club, "GET", "/people") == (503, "people_unavailable")


def test_another_provider_has_its_own_page(settings: Settings, session: Session) -> None:
    """Without the service the routes say that people are managed elsewhere."""
    client = TestClient(create_app(settings))
    client.cookies.update(cookies_of(session, "Ana", "admin"))
    reply = call(client, "GET", "/api/v1/admin/people")
    assert (reply.status_code, code_of(reply)) == (503, "people_elsewhere")


def test_a_sign_in_is_remembered(session: Session) -> None:
    """The day counts, and a provider without short names leaves nothing."""
    now = datetime(2026, 12, 29, 10, tzinfo=UTC)
    for day in (0, 1):
        open_login(session, Identity("Rui", "reader", "s1", "rui"), now + timedelta(days=day))
    open_login(session, Identity("Ana", "reader", "s2"), now)
    row = session.scalars(select(KnownPerson)).one()
    assert (row.username, row.subject, row.last_login_on) == ("rui", "s1", date(2026, 12, 30))


def test_a_provider_and_a_service_of_another_kind(club: Club) -> None:
    """An answer that this version does not know is a service that does not work."""
    know(club.session, "novo", "Novo")
    assert club.people().keys() == {"chefe", "rui"}
    answers = iter(
        (
            httpx.Response(200, text="[]"),
            httpx.Response(200, text="not json"),
            httpx.Response(500, text="<html>"),
            httpx.Response(409, json={"code": "new_reason"}),
        )
    )
    people = People(
        httpx.Client(
            base_url="http://people", transport=httpx.MockTransport(lambda _request: next(answers))
        )
    )
    for _ in range(4):
        with pytest.raises(ApiError, match="does not answer"):
            people.everybody()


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


def test_an_ended_link_is_forgotten_after_a_month(session: Session) -> None:
    """The name and the address go with it."""
    now = datetime.now(UTC)
    for number, (age, used) in enumerate(((29, False), (31, False), (29, True), (31, True))):
        ended = now - timedelta(days=age)
        session.add(
            AccountLink(
                token_hash=str(number),
                kind="invitation",
                username=str(number),
                created_by="Ana",
                created_at=ended,
                expires_at=now + timedelta(days=1) if used else ended,
                used_at=ended if used else None,
            )
        )
    session.commit()
    prune_links(session, now)
    assert set(session.scalars(select(AccountLink.username))) == {"0", "2"}
