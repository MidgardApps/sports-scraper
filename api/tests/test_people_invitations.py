"""An admin invites people by mail."""

from callapi import code_of

from peoplekit import GOOD, Club, text_of


def test_an_invitation_says_who_invites_and_for_what(club: Club) -> None:
    """There is no account before the person accepts, and the link shows no address."""
    made = club.invite("vitor", "operator")
    assert (made.state, made.role, made.invited_by) == ("sent", "operator", "Ana")
    assert "vitor" not in club.users()
    mail = club.mails[-1]
    assert "To: Pessoa vitor <vitor@example.org>" in mail.as_string()
    assert "aplicação de autenticação" in text_of(mail)
    link = club.open_link("preview", token=club.last_token())
    assert '"needs_second_factor":true' in link.text
    assert "vitor@example.org" not in link.text


def test_an_invitation_becomes_an_account(club: Club) -> None:
    """The password is chosen by the person, and the address leaves the database."""
    club.invite("vitor", "operator")
    assert club.open_link("accept", token=club.last_token(), password=GOOD).status_code == 204
    entry = club.users()["vitor"]
    assert str(entry["password"]).startswith("$argon2id$v=19$m=19456,t=2,p=1$")
    assert (entry["groups"], entry["email"]) == (["sports-operators"], "vitor@example.org")
    done = club.invitations()[0]
    assert (done.state, done.email, done.accepted_at is None) == ("accepted", "", False)


def test_an_invitation_works_once(club: Club) -> None:
    """Nobody opens it again, and there is nothing left to cancel."""
    made = club.invite()
    token = club.last_token()
    club.open_link("accept", token=token, password=GOOD)
    for reply in (
        club.open_link("preview", token=token),
        club.open_link("accept", token=token, password=GOOD),
    ):
        assert (reply.status_code, code_of(reply)) == (404, "link_invalid")
    assert club.refusal("DELETE", f"/invitations/{made.id}") == (404, "not_found")
