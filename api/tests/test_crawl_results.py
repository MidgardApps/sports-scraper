"""When the crawl reads a finished race again for the link to its results."""

from datetime import timedelta

import pytest
from crawlkit import CALENDAR, NOW, FixedAdapter, listed, run_errors, serve
from sqlalchemy.orm import Session

from sports_api.adapters import EventDraft
from sports_api.crawl import run_source
from sports_api.models import Event, EventChange
from sports_api.pipeline import upsert_event

LINK = "https://race.test/resultados?e=998"


def _page(link: str) -> EventDraft:
    """Return what the page of the race says after the race."""
    draft = listed(0, days=-3)
    draft.results_url = link
    return draft


def _run(
    session: Session, found: EventDraft | Exception | None, calls: list[str], *, days: int = 0
) -> None:
    """Run the source some days after the first look, with an empty calendar."""
    now = NOW + timedelta(days=days)
    run_source(session, FixedAdapter(detail=found), serve(calls), now, "events")


def _stored(session: Session, *, days: int = -3, status: str = "completed") -> Event:
    """Store a race without a results link."""
    draft = listed(0, days=days)
    draft.results_url = ""
    event = upsert_event(session, draft)
    event.status, event.timing_provider = status, ""
    session.commit()
    return event


def test_a_finished_race_gets_its_link(session: Session) -> None:
    """Once, with the news for the followers and the company that timed it."""
    event = _stored(session)
    calls: list[str] = []
    _run(session, _page(LINK), calls)
    session.expire_all()
    assert calls == [CALENDAR, "https://example.test/e0"]
    assert (event.results_url, event.timing_provider) == (LINK, "lap2go")
    assert [row.change_type for row in session.query(EventChange).all()] == ["results_published"]
    _run(session, _page("https://race.test/other"), calls, days=5)
    assert calls[2:] == [CALENDAR]


@pytest.mark.parametrize(
    ("days", "status"), [(-15, "completed"), (-3, "cancelled"), (0, "upcoming")]
)
def test_other_races_are_not_read_again(session: Session, days: int, status: str) -> None:
    """An old one, one that was not run, and one of today."""
    _stored(session, days=days, status=status)
    calls: list[str] = []
    _run(session, _page(LINK), calls)
    assert calls == [CALENDAR]


def test_a_source_without_results_is_not_asked(session: Session) -> None:
    """Its pages never link them, so the requests would be wasted."""
    _stored(session)
    calls: list[str] = []
    adapter = FixedAdapter(detail=_page(LINK))
    adapter.links_results = False
    run_source(session, adapter, serve(calls), NOW, "events")
    assert calls == [CALENDAR]


@pytest.mark.parametrize("found", [None, _page(""), ValueError("odd page")])
def test_a_page_without_a_link_changes_nothing(
    session: Session, found: EventDraft | Exception | None
) -> None:
    """The next crawls look again. A page that breaks the parser is reported."""
    event = _stored(session)
    _run(session, found, [])
    session.expire_all()
    assert event.results_url == ""
    assert any("odd page" in text for text in run_errors(session)) == isinstance(found, ValueError)


def test_an_unreadable_page_is_reported(session: Session) -> None:
    """The race stays as it was."""
    event = _stored(session)
    run_source(session, FixedAdapter(), serve([], broken=("/e0",)), NOW, "events")
    session.expire_all()
    assert event.results_url == ""
    assert any("500" in text for text in run_errors(session))


def test_a_link_before_the_race_is_not_kept(session: Session) -> None:
    """It leads to an empty list or to the results of the year before."""
    coming = listed(0, days=10)
    coming.results_url = ""
    page = _page(LINK)
    run_source(session, FixedAdapter(coming, detail=page), serve([]), NOW, "events")
    assert session.query(Event).one().results_url == ""
