"""A length inside a cursor is a finite number."""

import base64
import uuid

import pytest
from callapi import call, code_of
from sqlalchemy.orm import Session
from test_api import _client

from sports_api.config import Settings


def _cursor(sort: str, key: str) -> str:
    """Build a cursor the way the list does, with any key."""
    raw = "\x1f".join((sort, key, str(uuid.uuid4())))
    return base64.urlsafe_b64encode(raw.encode()).decode()


@pytest.mark.parametrize("number", ["nan", "inf", "-inf"])
@pytest.mark.parametrize(
    ("sort", "tail", "point"),
    [("distance_km", "", {}), ("near", "|2027-01-01", {"near": "38.7,-9.1"})],
)
def test_a_cursor_without_a_number_is_refused(
    session: Session, settings: Settings, sort: str, tail: str, point: dict[str, str], number: str
) -> None:
    """PostgreSQL would compare with it and answer an empty page, which looks like the end."""
    _ = session
    params = {"sort": sort, "cursor": _cursor(sort, number + tail), **point}
    refused = call(_client(settings), "GET", "/api/v1/events", params=params)
    assert refused.status_code == 400
    assert code_of(refused) == "bad_cursor"
