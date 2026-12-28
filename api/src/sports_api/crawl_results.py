"""The results link of a race that was run in the last days."""

from datetime import timedelta

from sqlalchemy import select

from sports_api.adapters_types import PAGE_CAP
from sports_api.attributes import timing_of_source
from sports_api.crawl_context import Crawl, url_is_denied
from sports_api.httpcache import due_first
from sports_api.models import Event, EventSource
from sports_api.pipeline_changes import tracked
from sports_api.urls import safe_http_url

# Results appear within days. After that, an operator can still add the link.
_DAYS = 14
_AGE = timedelta(days=2)


def read_results_links(crawl: Crawl) -> None:
    """Read the pages of finished races again, only for the link to their results.

    Args:
        crawl: The running scrape. Its adapter says whether the pages show such a link.
    """
    if not crawl.adapter.links_results:
        return
    waiting = _finished(crawl)
    fresh_since = dict.fromkeys(waiting, crawl.now - _AGE)
    cap = crawl.settings.detail_page_cap if crawl.settings is not None else PAGE_CAP
    for url in due_first(crawl.session, list(waiting), fresh_since, crawl.now)[:cap]:
        link = _link_on(crawl, url)
        if link:
            with tracked(crawl.session, waiting[url]):
                _store(waiting[url], crawl.adapter.source_id, link)
        crawl.session.commit()


def _finished(crawl: Crawl) -> dict[str, Event]:
    """Map the page of each finished race that has no results link to the race."""
    today = crawl.now.date()
    stmt = (
        select(EventSource.source_url, Event)
        .join(Event, EventSource.event_id == Event.id)
        .where(
            EventSource.source_id == crawl.adapter.source_id,
            Event.results_url == "",
            Event.status != "cancelled",
            Event.start_date < today,
            Event.start_date >= today - timedelta(days=_DAYS),
        )
        .order_by(Event.start_date.desc(), Event.id)
    )
    skipped = {"", *crawl.adapter.calendar_urls()}
    return {
        url: event
        for url, event in crawl.session.execute(stmt)
        if url not in skipped and not url_is_denied(url, crawl.settings)
    }


def _link_on(crawl: Crawl, url: str) -> str:
    """Return the results link of a page. A page that fails is recorded on the run."""
    page = crawl.fetch(url)
    if page is None:
        return ""
    try:
        draft = crawl.adapter.detail(page)
    except Exception as exc:
        crawl.fail(url, exc)
        return ""
    return "" if draft is None else safe_http_url(draft.results_url)


def _store(event: Event, source_id: str, link: str) -> None:
    """Set the link, and the timing company that it names."""
    event.results_url = link
    event.timing_provider = event.timing_provider or timing_of_source(source_id, link)
