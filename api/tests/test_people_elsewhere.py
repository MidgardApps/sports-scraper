"""A service for people that is away, that is unknown, or that is not there."""

from datetime import UTC, date, datetime, timedelta

import httpx
import pytest
from callapi import call, code_of
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import cookies_of
from peoplekit import GOOD, Club, know
from sports_api.access import Identity, open_login
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.models import KnownPerson
from sports_api.people import People
from sports_api.present import ApiError


def test_the_list_that_does_not_answer_changes_nothing(club: Club) -> None:
    """The page says so, and the link still works later."""
    club.invite()
    token = club.last_token()
    club.service_works = False
    assert club.refusal("GET", "/people") == (503, "people_unavailable")
    assert club.open_link("accept", token=token, password=GOOD).status_code == 503
    club.service_works = True
    club.file.write_text("users: [", encoding="utf-8")
    assert club.refusal("GET", "/people") == (503, "people_unavailable")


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
