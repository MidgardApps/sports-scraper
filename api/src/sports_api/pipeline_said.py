"""What each source said last, so that two sources that disagree do not take turns.

A race with several sources keeps a stored value until one of them says something new.
"""

from dataclasses import replace

from sports_api.adapters import DistanceDraft, EventDraft
from sports_api.models import Event, EventSource
from sports_api.pipeline_windows import effective_windows
from sports_api.textutil import field_of, normalize_name

METRICS = (
    "elevation_gain_m",
    "elevation_loss_m",
    "max_altitude_m",
    "cutoff_minutes",
    "aid_stations_count",
    "itra_points",
    "min_age",
    "max_participants",
    "spots_remaining",
)
_TEXTS = ("utmb_index_category", "gpx_url", "course_map_url")
_PRICE = "price"
# A page that renames its races every day must not fill the column.
_MOST = 60

type Facts = dict[str, str]


def settle_facts(event: Event, draft: EventDraft, link: EventSource, price: str) -> None:
    """Mark what a source only repeats, and remember what it says now.

    Args:
        event: Stored event.
        draft: Incoming event. Its distances are replaced by marked copies.
        link: The source, with what it said before.
        price: Lowest and highest price of the draft, or blank.
    """
    before = link.announced_facts or {}
    said = {_key(item): _facts(item) for item in draft.distances}
    if price:
        said[_PRICE] = {_PRICE: price}
    if event.source_count > 1:
        draft.repeats_price = _PRICE in _repeated(before, said, _PRICE)
        draft.distances = [
            replace(item, repeated=_repeated(before, said, _key(item))) for item in draft.distances
        ]
    link.announced_facts = _remember(before, said)


def _remember(before: dict[str, Facts], said: dict[str, Facts]) -> dict[str, Facts]:
    """Add what was said now. A calendar says less than its event page, so nothing is dropped."""
    kept = {name: facts for name, facts in before.items() if name not in said}
    now = {name: {**before.get(name, {}), **facts} for name, facts in said.items()}
    return dict(list({**kept, **now}.items())[-_MOST:])


def _repeated(before: dict[str, Facts], said: dict[str, Facts], key: str) -> frozenset[str]:
    """Return the facts that are not news. A source that says one for the first time is not."""
    old = before.get(key, {})
    return frozenset(
        name for name, value in said.get(key, {}).items() if old.get(name, value) == value
    )


def _key(item: DistanceDraft) -> str:
    """Name a distance of one source."""
    return f"{item.sub_discipline}:{normalize_name(item.name)}"


def _facts(item: DistanceDraft) -> Facts:
    """Return the stated values of a distance as text."""
    values = {name: field_of(item, name) for name in (*METRICS, *_TEXTS, "start_datetime")}
    facts: Facts = {name: str(value) for name, value in values.items() if value not in (None, "")}
    if item.surface_type != "mixed":
        facts["surface_type"] = item.surface_type
    for tier in effective_windows(item):
        facts[f"phase:{tier.phase_name}"] = "|".join(
            str(part)
            for part in (
                tier.opens_at,
                tier.closes_at,
                tier.price_cents,
                tier.federated_price_cents,
                tier.insurance_cents,
            )
        )
    return facts
