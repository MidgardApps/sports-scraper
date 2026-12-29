"""An admin manages who has access."""

from datetime import UTC, datetime

from callapi import call
from starlette.testclient import TestClient

from accesskit import cookies_of, made_token
from peoplekit import OLD, Club, know
from sports_api.access import person_of
from sports_api.guard import PLAIN_COOKIE
from sports_api.models import KnownPerson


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
    assert club.refusal("DELETE", "/people/rui") == (404, "no_person")


def test_nobody_changes_the_own_access(club: Club) -> None:
    """An admin cannot lock the door from outside by mistake."""
    for method, path, body in (
        ("PUT", "/people/chefe/role", {"role": "reader"}),
        ("DELETE", "/people/chefe", {}),
        ("POST", "/people/chefe/password-link", {"is_locked": True}),
    ):
        assert club.refusal(method, path, **body) == (409, "own_account")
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
        assert club.refusal(method, path, **body) == (409, "last_admin")
    club.ask("PUT", "/people/rui/role", role="admin")
    assert club.ask("DELETE", "/people/chefe").status_code == 204
