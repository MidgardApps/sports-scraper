"""Invitations that end, and mails that fail."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from peoplekit import GOOD, Club
from sports_api.account_prune import prune_links
from sports_api.models import AccountLink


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


def test_an_invitation_expires(club: Club) -> None:
    """It can be sent again, or replaced by a new one for the same name."""
    made = club.invite()
    token = club.last_token()
    assert 13 < (datetime.fromisoformat(made.expires_at) - datetime.now(UTC)).days + 1 <= 14
    club.age(15)
    assert club.invitations()[0].state == "expired"
    assert club.open_link("accept", token=token, password=GOOD).status_code == 404
    assert club.ask("POST", f"/invitations/{made.id}/send").status_code == 200
    assert club.invitations()[0].state == "sent"
    club.age(15)
    club.invite()
    assert [row.state for row in club.invitations()] == ["sent"]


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
