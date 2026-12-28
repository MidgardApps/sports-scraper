"""A source that only repeats itself does not replace what another one said."""

from datetime import UTC, datetime

from sqlalchemy.orm import Session
from test_pipeline import _draft

from sports_api.adapters import EventDraft
from sports_api.adapters_types import WindowDraft
from sports_api.models import EnrollmentWindow, Event, EventChange, RaceDistance
from sports_api.pipeline import upsert_event


def _climbs(source: str, metres: int) -> EventDraft:
    """Return a page that gives a climb, and a price without the dates of a phase."""
    draft = _draft(source)
    (distance,) = draft.distances
    distance.elevation_gain_m, distance.opens_at = metres, None
    distance.price_cents = metres
    return draft


def _facts(session: Session) -> tuple[int | None, int | None]:
    """Return the climb and the price as a reader sees them."""
    session.commit()
    session.expire_all()
    distance = session.query(RaceDistance).one()
    return distance.elevation_gain_m, session.query(Event).one().price_min_cents


def test_two_climbs_and_two_bare_prices_do_not_take_turns(session: Session) -> None:
    """The first ones stay, however often both pages are read."""
    for _crawl in range(3):
        for draft in (_climbs("atrp", 800), _climbs("lap2go", 900)):
            upsert_event(session, draft)
            assert _facts(session) == (800, 800)
    assert session.query(EventChange).count() == 0


def test_a_source_that_changes_its_climb_is_followed(session: Session) -> None:
    """The other page still says the old one, and does not bring it back."""
    upsert_event(session, _climbs("atrp", 800))
    upsert_event(session, _climbs("lap2go", 900))
    for _crawl in range(2):
        upsert_event(session, _climbs("lap2go", 950))
        upsert_event(session, _climbs("atrp", 800))
        assert _facts(session) == (950, 950)


def test_a_calendar_that_says_less_forgets_nothing(session: Session) -> None:
    """The entry of a calendar has no climb. The event page that repeats it brings no news."""
    upsert_event(session, _climbs("atrp", 800))
    upsert_event(session, _climbs("lap2go", 900))
    silent = _climbs("lap2go", 900)
    silent.distances = []
    upsert_event(session, silent)
    upsert_event(session, _climbs("lap2go", 950))
    assert _facts(session) == (950, 950)


def test_a_second_source_fills_what_is_unknown(session: Session) -> None:
    """Nobody said it before, so there is no disagreement."""
    upsert_event(session, _draft("atrp"))
    draft = _climbs("lap2go", 900)
    draft.distances[0].surface_type = "trail"
    upsert_event(session, draft)
    assert _facts(session)[0] == 900
    assert session.query(RaceDistance).one().surface_type == "trail"


def test_one_phase_with_two_prices_keeps_the_first(session: Session) -> None:
    """Both pages call the phase the same. The second one still adds the price of members."""
    upsert_event(session, _draft("atrp"))
    other = _draft("lap2go")
    other.distances[0].windows = [
        WindowDraft("Regular", None, datetime(2026, 5, 1, tzinfo=UTC), 1900, 1200, 300)
    ]
    for _crawl in range(2):
        upsert_event(session, other)
        upsert_event(session, _draft("atrp"))
    window = session.query(EnrollmentWindow).one()
    assert (window.price_cents, window.closes_at.month) == (1500, 6)
    assert (window.federated_price_cents, window.insurance_cents) == (1200, 300)


def test_a_page_with_new_names_every_day_does_not_fill_the_row(session: Session) -> None:
    """Only the latest names are remembered."""
    for day in range(70):
        draft = _climbs("atrp", 800)
        draft.distances[0].name = f"Curto {day}"
        event = upsert_event(session, draft)
    facts = event.sources[0].announced_facts or {}
    assert len(facts) == 60
    assert "trail:curto 69" in facts
