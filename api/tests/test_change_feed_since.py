"""A reader that began with a time goes on with the cursor alone."""

import base64
import hashlib

from callapi import call
from sqlalchemy.orm import Session
from test_api import _client

from sports_api.config import Settings
from test_change_feed_cursor import change, read, two_events

_FEED = "/api/v1/events/changes"


def test_a_reader_that_began_with_a_time_goes_on_with_the_cursor_alone(
    session: Session, settings: Settings
) -> None:
    """The position is past the time. A cursor of 1.9.0, which named the time, works with it."""
    first, _second = two_events(session)
    session.add_all([change(first, "date_changed"), change(first, "gpx_added")])
    session.commit()
    begin = "2020-01-01T00:00:00+00:00"
    page = read(settings, since=begin, limit=1)
    alone = read(settings, cursor=page.resume_cursor)
    assert [item.change_type for item in alone.items] == ["gpx_added"]
    assert read(settings, since=begin, cursor=page.resume_cursor).items == alone.items
    seq = base64.urlsafe_b64decode(page.resume_cursor or "").decode().split("|")[1]
    named = hashlib.sha256(f"{begin}|".encode()).hexdigest()[:8]
    old = base64.urlsafe_b64encode(f"v2|{seq}|{named}".encode()).decode()
    assert read(settings, since=begin, cursor=old).items == alone.items
    refused = call(_client(settings), "GET", _FEED, params={"cursor": old})
    assert refused.status_code == 400
