"""The route of the layouts, and the migration that adds them."""

import os

import pytest
from alembic import command
from alembic.config import Config
from callapi import call
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from accesskit import ORIGIN, READER, cookies_of
from sports_api.app import create_app
from sports_api.config import Settings
from sports_api.db import make_engine
from sports_api.layouts import _digest
from sports_api.models_llm import ResultLayout
from sports_api.schema_layouts import LayoutOut
from test_layouts import ROLES, TABLE

PATH = "/api/v1/results/layout"
_CHOICE = text(
    "INSERT INTO llm_profiles (use, provider, model, daily_budget) "
    "VALUES ('results', 'gemini', 'm', 1)"
)


def test_a_program_gets_a_stored_layout(session: Session, settings: Settings) -> None:
    """A reader token is enough, because nothing of the catalog changes."""
    session.add(ResultLayout(digest=_digest(TABLE), platform="example.org", roles=ROLES, model="m"))
    session.commit()
    client = TestClient(create_app(settings))
    reply = call(client, "POST", PATH, headers=READER, body=TABLE.model_dump())
    assert LayoutOut.model_validate_json(reply.content).columns.time == 3


def test_a_person_and_a_stranger_get_none(session: Session, settings: Settings) -> None:
    """Only programs read lists. A tester cannot spend the budget."""
    body = TABLE.model_dump()
    client = TestClient(create_app(settings))
    assert call(client, "POST", PATH, body=body).status_code == 401
    client.cookies.update(cookies_of(session, "ana"))
    assert call(client, "POST", PATH, headers=ORIGIN, body=body).status_code == 403


def test_the_migration_goes_down_and_up(session: Session, settings: Settings) -> None:
    """The chosen model of the results goes, and the others stay."""
    session.execute(_CHOICE)
    session.execute(text("INSERT INTO llm_usage (day, calls) VALUES ('2026-12-28', 5)"))
    session.commit()
    session.close()
    os.environ["DATABASE_URL"] = settings.database_url
    config = Config("alembic.ini")
    engine = make_engine(settings)
    try:
        command.downgrade(config, "c4a9e2b7d831")
        with engine.connect() as link, pytest.raises(IntegrityError):
            link.execute(_CHOICE)
        command.upgrade(config, "head")
        with engine.begin() as link:
            link.execute(_CHOICE)
            counts = link.execute(text("SELECT calls, results_calls FROM llm_usage")).one()
        assert tuple(counts) == (5, 0)
    finally:
        command.upgrade(config, "head")
        engine.dispose()
